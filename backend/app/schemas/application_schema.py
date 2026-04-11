from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ApplicationStage = Literal["applied", "screening", "interview", "offer", "hired"]


class ApplicationCreate(BaseModel):
    candidate_id: int
    job_id: int
    cover_letter: str | None = None


class ApplicationStageUpdate(BaseModel):
    stage: ApplicationStage
    notes: str | None = None


class ApplicationResponse(BaseModel):
    id: int
    candidate_id: int
    job_id: int
    stage: ApplicationStage
    notes: str | None = None
    match_score: float
    applied_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PipelineMetrics(BaseModel):
    applied: int = 0
    screening: int = 0
    interview: int = 0
    offer: int = 0
    hired: int = 0


class MatchResult(BaseModel):
    candidate_id: int
    candidate_name: str
    score: float = Field(..., ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    experience_alignment: float
