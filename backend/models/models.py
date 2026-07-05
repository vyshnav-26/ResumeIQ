from pydantic import BaseModel, Field
from typing import List, Dict, Optional

# --- Request Models ---
class AnalysisRequest(BaseModel):
    resume_text: Optional[str] = None
    job_description: Optional[str] = None

# --- Skill and JD comparison Sub-models ---
class MatchedSkill(BaseModel):
    name: str
    reason: str

class MissingSkill(BaseModel):
    name: str
    reason: str

# --- ATS Check Sub-models ---
class ATSIssue(BaseModel):
    issue_type: str
    detected: str
    why_problem: str
    how_to_fix: str

# --- Content Quality Check Sub-models ---
class SummaryCheck(BaseModel):
    status: str
    score: float
    feedback: str
    original_text: Optional[str] = None
    suggested_text: Optional[str] = None

class EducationPlacementCheck(BaseModel):
    status: str
    score: float
    feedback: str
    suggested_action: Optional[str] = None

class BulletSuggestion(BaseModel):
    original_text: str
    suggested_text: str
    rationale: str

class BulletPointsCheck(BaseModel):
    score: float
    suggestions: List[BulletSuggestion] = []

class DensityCheck(BaseModel):
    status: str
    score: float
    feedback: str

class ActionVerbsCheck(BaseModel):
    status: str
    score: float
    feedback: str

class WritingChecks(BaseModel):
    summary: SummaryCheck
    education: EducationPlacementCheck
    bullets: BulletPointsCheck
    density: DensityCheck
    action_verbs: ActionVerbsCheck

# --- Unified API Response Model ---
class AnalysisResponse(BaseModel):
    match_percentage: float
    matched_skills: List[MatchedSkill] = []
    missing_skills: List[MissingSkill] = []
    fit_narrative: str
    seniority: str
    skills_by_category: Dict[str, List[str]] = {}
    
    # ATS
    ats_score: float
    ats_issues: List[ATSIssue] = []
    
    # Writing & Scores
    quality_score: float
    experience_score: float
    education_score: float
    project_score: float
    overall_hiring_readiness: float
    
    writing_checks: WritingChecks
    
    # Meta
    is_fallback: bool = False

# --- LLM Output Parsing Schemas ---
class SkillsByCategory(BaseModel):
    programming_languages: List[str] = []
    web_frontend: List[str] = []
    backend_apis: List[str] = []
    data_ai: List[str] = []
    databases: List[str] = []
    devops_cloud: List[str] = []
    soft_skills: List[str] = []
    other: List[str] = []

class SkillExtractionSchema(BaseModel):
    seniority: str
    skills: SkillsByCategory
    inferred_skills_explanation: str

class JDComparisonSchema(BaseModel):
    matched_skills: List[MatchedSkill]
    missing_skills: List[MissingSkill]
    fit_narrative: str
    experience_score: float = Field(..., description="0-100 relevance score for experience")
    education_score: float = Field(..., description="0-100 relevance score for education")
    project_score: float = Field(..., description="0-100 relevance score for projects")

