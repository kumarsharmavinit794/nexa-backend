from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.crud.application_crud import create_application, list_applications
from app.crud.candidate_crud import get_candidate
from app.crud.job_crud import get_job
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.application_schema import ApplicationCreate, ApplicationResponse


router = APIRouter(prefix="/applications", tags=["applications"])


def _calculate_match_score(candidate_skills: list[str], required_skills: list[str]) -> float:
    if not required_skills:
        return 100.0
    overlap = len(set(skill.lower() for skill in candidate_skills) & set(skill.lower() for skill in required_skills))
    return round((overlap / len(required_skills)) * 100, 2)


@router.get("", response_model=list[ApplicationResponse])
def list_applications_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    job_id: int | None = None,
    candidate_id: int | None = None,
) -> list[ApplicationResponse]:
    applications = list_applications(db, job_id=job_id, candidate_id=candidate_id)
    return [ApplicationResponse.model_validate(application) for application in applications]


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application_endpoint(
    application_in: ApplicationCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> ApplicationResponse:
    candidate = get_candidate(db, application_in.candidate_id)
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")

    job = get_job(db, application_in.job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    application = create_application(
        db,
        application_in,
        match_score=_calculate_match_score(candidate.skills, job.required_skills),
    )
    return ApplicationResponse.model_validate(application)
