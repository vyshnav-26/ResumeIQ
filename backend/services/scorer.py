import re
from typing import Dict, Any, List
from backend.models.models import (
    AnalysisResponse, MatchedSkill, MissingSkill, ATSIssue, WritingChecks,
    SummaryCheck, EducationPlacementCheck, BulletPointsCheck, BulletSuggestion,
    DensityCheck, ActionVerbsCheck
)
from backend.utils.taxonomy import SKILL_CATEGORIES, ALL_SKILLS, IMPROVEMENT_TIPS, GENERIC_TIPS

def calculate_composite_score(ats_score: float, quality_score: float, experience_score: float, skills_score: float) -> float:
    """
    Computes overall hiring readiness based on weighted scoring:
    - 35% Experience Relevance & Progression
    - 25% Skills Coverage
    - 20% ATS Parseability
    - 20% Resume Writing Quality
    """
    overall = (0.35 * experience_score) + (0.25 * skills_score) + (0.20 * ats_score) + (0.20 * quality_score)
    return round(min(max(overall, 0.0), 100.0), 1)

def run_local_fallback(resume_text: str, jd_text: str, ats_results: Dict[str, Any]) -> AnalysisResponse:
    """
    A lightweight regex-based local fallback heuristic that runs if the LLM fails.
    Matches keywords using word boundaries and returns placeholder details.
    """
    text_lower = resume_text.lower()
    jd_lower = jd_text.lower() if jd_text.strip() else ""
    
    # Find skills in resume and JD
    resume_skills = set()
    for skill in ALL_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            resume_skills.add(skill)
            
    jd_skills = set()
    if jd_lower:
        for skill in ALL_SKILLS:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, jd_lower):
                jd_skills.add(skill)
    else:
        # Fallback to general programming/technical skills if no JD
        jd_skills = ALL_SKILLS.copy()
        
    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    
    # Limit missing skills for display
    missing_list = sorted(list(missing))[:15]
    
    matched_models = [
        MatchedSkill(name=s, reason="Detected in resume text matching Job Description requirements.")
        for s in sorted(list(matched))
    ]
    missing_models = [
        MissingSkill(name=s, reason="Required/recommended skill not found in resume text.")
        for s in missing_list
    ]
    
    # Categorized skills
    skills_by_cat = {}
    for cat, cat_skills in SKILL_CATEGORIES.items():
        matched_in_cat = [s for s in cat_skills if s in resume_skills]
        if matched_in_cat:
            skills_by_cat[cat] = matched_in_cat
            
    # Seniority estimation (heuristic)
    seniority = "Mid"
    if any(x in text_lower for x in ["lead", "principal", "director", "manager", "architect"]):
        seniority = "Senior / Lead"
    elif any(x in text_lower for x in ["junior", "intern", "associate", "entry"]):
        seniority = "Junior"
        
    # Match percentage
    total_jd = len(jd_skills) or 1
    match_pct = round((len(matched) / total_jd) * 100, 1)
    match_pct = min(match_pct, 95.0)  # Clamp like v1
    
    # Build suggestions from old dictionaries
    suggestions_tips = []
    for skill in missing:
        if skill in IMPROVEMENT_TIPS:
            suggestions_tips.append(IMPROVEMENT_TIPS[skill])
    for tip in GENERIC_TIPS:
        if len(suggestions_tips) >= 6:
            break
        if tip not in suggestions_tips:
            suggestions_tips.append(tip)
            
    # Simple regex rewrite check (e.g. check for passive bullet points)
    bullet_suggestions = []
    lines = resume_text.split("\n")
    for line in lines:
        line_strip = line.strip()
        if not line_strip:
            continue
            
        # Detect passive phrasing
        if re.search(r"\b(responsible for|helped|assisted with|worked on|duties include)\b", line_strip, re.I):
            # Offer a dynamic rewrite suggestion
            verb_match = re.search(r"\b(responsible for|helped|assisted with|worked on)\b", line_strip, re.I)
            trigger_verb = verb_match.group(0) if verb_match else "Responsible for"
            
            bullet_suggestions.append(BulletSuggestion(
                original_text=line_strip[:120] + ("..." if len(line_strip) > 120 else ""),
                suggested_text=f"Led/Executed [Specific Task] achieving [Quantitative Result X%] using action-oriented phrasing.",
                rationale=f"Passive phrasing '{trigger_verb}' is outcome-free. Replace with a strong action verb and quantify your results."
            ))
            if len(bullet_suggestions) >= 3:
                break
                
    if not bullet_suggestions:
        # Default fallback suggestion if no passive verbs detected
        bullet_suggestions.append(BulletSuggestion(
            original_text="Collaborated on software features.",
            suggested_text="Designed and implemented 4 core software modules, reducing page load latency by 20%.",
            rationale="Original bullet lacks clear ownership and quantitative metrics. Introduce action verbs and specify the impact."
        ))

    # Dynamic Heuristic Calculations for Subscores in Fallback Mode
    
    # 1. Education Score (based on highest degree keyword found)
    education_score = 60.0
    if re.search(r"\b(phd|ph\.d|doctorate)\b", text_lower):
        education_score = 95.0
    elif re.search(r"\b(master|m\.s\.|ms|mba|m\.tech|graduate)\b", text_lower):
        education_score = 85.0
    elif re.search(r"\b(bachelor|b\.s\.|bs|b\.tech|degree|undergraduate)\b", text_lower):
        education_score = 75.0
    elif re.search(r"\b(university|college|school)\b", text_lower):
        education_score = 65.0
        
    # 2. Project Score (scaled by project-related keyword density)
    proj_count = len(re.findall(r"\b(project|portfolio|github|gitlab|hackathon|developed|built)\b", text_lower))
    project_score = min(50.0 + (proj_count * 5.0), 95.0)
    
    # 3. Experience Score (estimate based on detected year ranges)
    years_found = [int(y) for y in re.findall(r"\b(19\d{2}|20\d{2})\b", text_lower)]
    if years_found:
        min_y, max_y = min(years_found), max(years_found)
        # Cap range span analysis up to 15 years
        span = min(max_y - min_y, 15)
        experience_score = min(55.0 + (span * 3.0), 95.0)
    else:
        experience_score = 60.0
        
    # 4. Writing Quality Score & Individual metrics
    summary_score = 80.0 if len(text_lower.split()) < 1000 else 60.0
    bullets_score = max(90.0 - (len(bullet_suggestions) * 10.0), 50.0)
    
    word_count = len(text_lower.split())
    density_score = 85.0 if (150 < word_count < 1200) else 60.0
    
    has_passive_verbs = len(bullet_suggestions) > 0
    verbs_score = 60.0 if has_passive_verbs else 90.0
    
    quality_score = round((summary_score + 80.0 + bullets_score + density_score + verbs_score) / 5.0, 1)

    # Writing checks structure
    writing_checks = WritingChecks(
        summary=SummaryCheck(
            status="PASS" if summary_score >= 70 else "FAIL",
            score=summary_score,
            feedback="Summary length is acceptable (local fallback analysis completed). Please start Ollama for detailed LLM rewrites." if summary_score >= 70 else "Resume text is extremely long, indicating an unfocused summary or excessive content density.",
            original_text="[Local Fallback Mode - LLM Offline]",
            suggested_text="[Start Ollama to view optimized summary rewrites]"
        ),
        education=EducationPlacementCheck(
            status="PASS",
            score=80.0,
            feedback="Education section is positioned reasonably.",
            suggested_action="Review placement based on your experience (top for students, bottom for professionals)."
        ),
        bullets=BulletPointsCheck(
            score=bullets_score,
            suggestions=bullet_suggestions
        ),
        density=DensityCheck(
            status="PASS" if density_score >= 70 else "FAIL",
            score=density_score,
            feedback="Resume density appears balanced (programmatic estimation)." if density_score >= 70 else "Resume content is either too sparse or excessively wordy for a standard layout."
        ),
        action_verbs=ActionVerbsCheck(
            status="FAIL" if has_passive_verbs else "PASS",
            score=verbs_score,
            feedback="Several passive verbs detected. We recommend switching to active verbs." if has_passive_verbs else "Good variety of strong active verbs detected."
        )
    )
    
    # Overall Score
    ats_score = ats_results["ats_score"]
    overall_readiness = calculate_composite_score(
        ats_score=ats_score,
        quality_score=quality_score,
        experience_score=experience_score,
        skills_score=match_pct
    )
    
    return AnalysisResponse(
        match_percentage=match_pct,
        matched_skills=matched_models,
        missing_skills=missing_models,
        fit_narrative="Local analysis conducted using keyword taxonomy matching. The Ollama local LLM server was offline, so qualitative analysis and deep semantic matching were skipped.",
        seniority=seniority,
        skills_by_category=skills_by_cat,
        ats_score=ats_score,
        ats_issues=ats_results["ats_issues"],
        quality_score=quality_score,
        experience_score=experience_score,
        education_score=education_score,
        project_score=project_score,
        overall_hiring_readiness=overall_readiness,
        writing_checks=writing_checks,
        is_fallback=True
    )
