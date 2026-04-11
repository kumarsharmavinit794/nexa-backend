from pydantic import BaseModel

from app.schemas.application_schema import PipelineMetrics


class DashboardAnalyticsResponse(BaseModel):
    jobs_total: int
    candidates_total: int
    applications_total: int
    pipeline: PipelineMetrics
