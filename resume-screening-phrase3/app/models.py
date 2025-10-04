from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class JobDescription(BaseModel):
    title: str
    description: str
    required_skills: List[str] = []
    nice_to_have_skills: List[str] = []
    target_experience_years: int = 0

class ResumeParsed(BaseModel):
    id: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    total_experience_years: Optional[float] = None
    education: List[Dict[str, Any]] = []
    work_experience: List[Dict[str, Any]] = []
    skills: List[str] = []
    raw_text: str

class ScoreResult(BaseModel):
    resume_id: str
    overall_score: float
    components: Dict[str, Any]
    red_flags: List[str] = []
    matched_skills: List[str] = []
    missing_skills: List[str] = []

class RankedResult(BaseModel):
    job: JobDescription
    results: List[ScoreResult]
