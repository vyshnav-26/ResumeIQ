import os
import json
from flask import Blueprint, request, jsonify
from backend.services.parser import parse_pdf
from backend.services.ats import analyze_ats
from backend.services.llm import LLMClient
from backend.services.scorer import calculate_composite_score, run_local_fallback
from backend.models.models import (
    SkillExtractionSchema, JDComparisonSchema, WritingChecks, AnalysisResponse
)

analyse_bp = Blueprint("analyse", __name__)

def load_prompt(filename: str, context: dict) -> str:
    """Loads a prompt template from prompts/ and replaces variables."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prompt_path = os.path.join(base_dir, "prompts", filename)
    
    if not os.path.exists(prompt_path):
        raise FileNotFoundError(f"Prompt template {filename} not found at {prompt_path}")
        
    with open(prompt_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    for key, val in context.items():
        content = content.replace(f"{{{{ {key} }}}}", str(val))
        content = content.replace(f"{{{{{key}}}}}", str(val))
        
    return content

@analyse_bp.route("/analyse", methods=["POST"])
def analyse_resume():
    resume_text = ""
    parser_results = {
        "text": "",
        "has_tables": False,
        "image_count": 0,
        "fonts": [],
        "links": [],
        "pages_word_positions": []
    }
    
    # 1. Parse PDF upload or get raw text
    if "resume_pdf" in request.files:
        pdf_file = request.files["resume_pdf"]
        if pdf_file.filename:
            try:
                pdf_bytes = pdf_file.read()
                parser_results = parse_pdf(pdf_bytes)
                resume_text = parser_results["text"]
            except Exception as e:
                return jsonify({"error": f"Failed to parse PDF: {str(e)}"}), 400
                
    # Fallback to plain text field
    if not resume_text:
        resume_text = request.form.get("resume_text", "")
        # If request is JSON
        if not resume_text and request.is_json:
            resume_text = request.json.get("resume_text", "")
            
        parser_results["text"] = resume_text
        
    if not resume_text.strip():
        return jsonify({"error": "Please upload a PDF or paste your resume text."}), 400
        
    jd_text = request.form.get("job_description", "")
    if not jd_text and request.is_json:
        jd_text = request.json.get("job_description", "")
        
    # 2. Programmatic ATS structural analysis
    ats_results = analyze_ats(parser_results)
    
    # 3. LLM Pipeline with local fallback path
    try:
        llm = LLMClient()
        
        # Step A: Skill Extraction
        skill_extraction_prompt = load_prompt("skill_extraction.md", {"resume_text": resume_text})
        skill_data = llm.generate_json(
            system_prompt="You are a skill extraction engine. Extract categorized skills and estimated seniority.",
            user_prompt=skill_extraction_prompt,
            schema_class=SkillExtractionSchema
        )
        
        # Step B: JD Comparison
        # If JD is empty, provide default comparative terms
        comparison_jd = jd_text if jd_text.strip() else "General Technical/Software Developer roles matching the candidate skills."
        jd_comparison_prompt = load_prompt("jd_comparison.md", {
            "candidate_seniority": skill_data["seniority"],
            "candidate_skills_json": json.dumps(skill_data["skills"]),
            "jd_text": comparison_jd
        })
        comparison_data = llm.generate_json(
            system_prompt="You are a recruitment comparison engine. Analyze candidate fit and score experience/education/projects.",
            user_prompt=jd_comparison_prompt,
            schema_class=JDComparisonSchema
        )
        
        # Step C: Rewrite Suggestions
        rewrite_prompt = load_prompt("rewrite_suggestions.md", {"resume_text": resume_text})
        writing_checks_data = llm.generate_json(
            system_prompt="You are a professional resume writer and editor. Evaluate style and offer bullet rewrites.",
            user_prompt=rewrite_prompt,
            schema_class=WritingChecks
        )
        
        # Calculate subscores and overall composite score
        ats_score = ats_results["ats_score"]
        # Quality score is the average of writing quality metric scores
        quality_score = round(
            (
                writing_checks_data["summary"]["score"] +
                writing_checks_data["education"]["score"] +
                writing_checks_data["bullets"]["score"] +
                writing_checks_data["density"]["score"] +
                writing_checks_data["action_verbs"]["score"]
            ) / 5.0,
            1
        )
        
        experience_score = comparison_data["experience_score"]
        education_score = comparison_data["education_score"]
        project_score = comparison_data["project_score"]
        
        # We can define skills_score as the match percentage
        total_skills_count = len(comparison_data["matched_skills"]) + len(comparison_data["missing_skills"])
        skills_score = round((len(comparison_data["matched_skills"]) / (total_skills_count or 1)) * 100, 1)
        skills_score = min(skills_score, 95.0)  # clamp like v1
        
        overall_readiness = calculate_composite_score(
            ats_score=ats_score,
            quality_score=quality_score,
            experience_score=experience_score,
            skills_score=skills_score
        )
        
        response_data = AnalysisResponse(
            match_percentage=skills_score,
            matched_skills=comparison_data["matched_skills"],
            missing_skills=comparison_data["missing_skills"],
            fit_narrative=comparison_data["fit_narrative"],
            seniority=skill_data["seniority"],
            skills_by_category=skill_data["skills"],
            ats_score=ats_score,
            ats_issues=ats_results["ats_issues"],
            quality_score=quality_score,
            experience_score=experience_score,
            education_score=education_score,
            project_score=project_score,
            overall_hiring_readiness=overall_readiness,
            writing_checks=writing_checks_data,
            is_fallback=False
        )
        
        return jsonify(response_data.model_dump())
        
    except Exception as err:
        print(f"LLM analysis failed: {err}. Running local fallback engine...")
        # Gracefully handle the error and fallback
        fallback_response = run_local_fallback(resume_text, jd_text, ats_results)
        return jsonify(fallback_response.model_dump())
