from datetime import datetime

from pydantic import BaseModel, Field


class StructuredJD(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


class JDProfileResponse(BaseModel):
    jd_hash: str
    structured_jd: StructuredJD
    cached: bool
    created_at: datetime | None = None


class SkillMatchResponse(BaseModel):
    resume_hash: str
    jd_hash: str
    matched_skills: list[str]
    missing_skills: list[str]
    weak_areas: list[str]
    resume_skills: list[str]
    jd_required_skills: list[str]
