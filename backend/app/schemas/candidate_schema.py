from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CandidateBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    summary: str | None = None
    total_experience_years: float = Field(0, ge=0)
    skills: list[str] = Field(default_factory=list)
    current_title: str | None = Field(default=None, max_length=255)
    current_company: str | None = Field(default=None, max_length=255)


class CandidateCreate(CandidateBase):
    resume_text: str | None = None
    parsed_resume: dict | None = None


class CandidateResponse(CandidateBase):
    id: int
    resume_text: str | None = None
    parsed_resume: dict | None = None
    profile_score: float
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CandidateUploadResponse(BaseModel):
    candidate: CandidateResponse
    extracted_skills: list[str]
    parsed_resume: dict
