from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.crud.job_crud import create_job, get_job, list_jobs, update_job
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.auth_schema import MessageResponse
from app.schemas.job_schema import JobCreate, JobResponse, JobStatus, JobUpdate


router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobResponse])
def list_jobs_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    status: JobStatus | None = None,
) -> list[JobResponse]:
    jobs = list_jobs(db, status=status)
    return [JobResponse.model_validate(job) for job in jobs]


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job_endpoint(
    job_in: JobCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> JobResponse:
    job = create_job(db, job_in, created_by_user_id=current_user.id)
    return JobResponse.model_validate(job)


@router.put("/{id}", response_model=JobResponse)
def update_job_endpoint(
    id: int,
    job_in: JobUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> JobResponse:
    job = get_job(db, id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    updated_job = update_job(db, job, job_in)
    return JobResponse.model_validate(updated_job)


@router.delete("/{id}", response_model=MessageResponse, response_model_exclude_none=True)
def delete_job_endpoint(
    id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> MessageResponse:
    job = get_job(db, id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    db.delete(job)
    db.commit()
    return MessageResponse(message="Job deleted successfully.")
