from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.application import Application
from app.db.models.candidate import Candidate
from app.db.models.job import Job
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.analytics_schema import DashboardAnalyticsResponse
from app.schemas.application_schema import PipelineMetrics


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def get_dashboard(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
) -> DashboardAnalyticsResponse:
    applications = db.query(Application).all()
    pipeline = PipelineMetrics()
    for application in applications:
        if hasattr(pipeline, application.stage):
            setattr(pipeline, application.stage, getattr(pipeline, application.stage) + 1)

    return DashboardAnalyticsResponse(
        jobs_total=db.query(Job).count(),
        candidates_total=db.query(Candidate).count(),
        applications_total=len(applications),
        pipeline=pipeline,
    )
