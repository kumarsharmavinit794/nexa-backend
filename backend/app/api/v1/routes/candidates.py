from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.crud.candidate_crud import create_candidate, list_candidates
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.candidate_schema import (
    CandidateCreate,
    CandidateResponse,
    CandidateUploadResponse,
)


router = APIRouter(prefix="/candidates", tags=["candidates"])


def _calculate_profile_score(skills: list[str], total_experience_years: float) -> float:
    score = min(100.0, len(skills) * 12.5 + total_experience_years * 7.5)
    return round(score, 2)


def _extract_skills_from_resume(resume_text: str, fallback_skills: list[str]) -> list[str]:
    if fallback_skills:
        return fallback_skills

    keywords = {
        "python",
        "fastapi",
        "sqlalchemy",
        "postgresql",
        "docker",
        "aws",
        "react",
    }
    extracted = [keyword for keyword in keywords if keyword in resume_text.lower()]
    return sorted(extracted)


@router.get("", response_model=list[CandidateResponse])
def list_candidates_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> list[CandidateResponse]:
    candidates = list_candidates(db)
    return [CandidateResponse.model_validate(candidate) for candidate in candidates]


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def create_candidate_endpoint(
    candidate_in: CandidateCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> CandidateResponse:
    candidate = create_candidate(
        db,
        candidate_in,
        profile_score=_calculate_profile_score(
            candidate_in.skills,
            candidate_in.total_experience_years,
        ),
    )
    return CandidateResponse.model_validate(candidate)


@router.post("/upload-resume", response_model=CandidateUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume_endpoint(
    full_name: Annotated[str, Form(...)],
    email: Annotated[str, Form(...)],
    phone: Annotated[str | None, Form()] = None,
    summary: Annotated[str | None, Form()] = None,
    total_experience_years: Annotated[float, Form()] = 0,
    current_title: Annotated[str | None, Form()] = None,
    current_company: Annotated[str | None, Form()] = None,
    skills: Annotated[str | None, Form()] = None,
    resume: Annotated[UploadFile | None, File()] = None,
    db: Annotated[Session, Depends(get_db)] = None,
    _: Annotated[User, Depends(get_current_user)] = None,
) -> CandidateUploadResponse:
    resume_text = ""
    if resume is not None:
        file_content = await resume.read()
        resume_text = file_content.decode("utf-8", errors="ignore")

    parsed_skills = [skill.strip() for skill in (skills or "").split(",") if skill.strip()]
    extracted_skills = _extract_skills_from_resume(resume_text, parsed_skills)
    parsed_resume = {
        "filename": resume.filename if resume is not None else None,
        "content_type": resume.content_type if resume is not None else None,
        "preview": resume_text[:500] if resume_text else None,
    }

    try:
        candidate_in = CandidateCreate(
            full_name=full_name,
            email=email,
            phone=phone,
            summary=summary,
            total_experience_years=total_experience_years,
            skills=extracted_skills,
            current_title=current_title,
            current_company=current_company,
            resume_text=resume_text or None,
            parsed_resume=parsed_resume,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors()) from exc

    candidate = create_candidate(
        db,
        candidate_in,
        profile_score=_calculate_profile_score(
            candidate_in.skills,
            candidate_in.total_experience_years,
        ),
    )
    return CandidateUploadResponse(
        candidate=CandidateResponse.model_validate(candidate),
        extracted_skills=extracted_skills,
        parsed_resume=parsed_resume,
    )
