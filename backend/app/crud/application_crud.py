from sqlalchemy.orm import Session

from app.db.models.application import Application
from app.schemas.application_schema import ApplicationCreate


def create_application(db: Session, application_in: ApplicationCreate, match_score: float) -> Application:
    application = Application(
        candidate_id=application_in.candidate_id,
        job_id=application_in.job_id,
        notes=application_in.cover_letter,
        match_score=match_score,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


def get_application(db: Session, application_id: int) -> Application | None:
    return db.query(Application).filter(Application.id == application_id).first()


def list_applications(
    db: Session,
    job_id: int | None = None,
    candidate_id: int | None = None,
) -> list[Application]:
    query = db.query(Application).order_by(Application.applied_at.desc())
    if job_id is not None:
        query = query.filter(Application.job_id == job_id)
    if candidate_id is not None:
        query = query.filter(Application.candidate_id == candidate_id)
    return query.all()


def update_application_stage(
    db: Session,
    application: Application,
    stage: str,
    notes: str | None,
) -> Application:
    application.stage = stage
    if notes is not None:
        application.notes = notes
    db.add(application)
    db.commit()
    db.refresh(application)
    return application
