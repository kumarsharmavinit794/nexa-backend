from sqlalchemy.orm import Session

from app.db.models.job import Job
from app.schemas.job_schema import JobCreate, JobUpdate


def create_job(db: Session, job_in: JobCreate, created_by_user_id: int) -> Job:
    job = Job(**job_in.model_dump(), created_by_user_id=created_by_user_id)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: int) -> Job | None:
    return db.query(Job).filter(Job.id == job_id).first()


def list_jobs(db: Session, status: str | None = None) -> list[Job]:
    query = db.query(Job).order_by(Job.created_at.desc())
    if status:
        query = query.filter(Job.status == status)
    return query.all()


def update_job(db: Session, job: Job, job_in: JobUpdate) -> Job:
    for field, value in job_in.model_dump(exclude_unset=True).items():
        setattr(job, field, value)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def set_job_status(db: Session, job: Job, status: str) -> Job:
    job.status = status
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
