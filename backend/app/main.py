from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes.analytics import router as analytics_router
from app.api.v1.routes.applications import router as applications_router
from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.candidates import router as candidates_router
from app.api.v1.routes.docs import router as docs_router
from app.api.v1.routes.jobs import router as jobs_router
from app.core.config import settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import engine
from app.services.postman_service import save_postman_collection


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    save_postman_collection(app)
    yield


def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.API_VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(auth_router, prefix=settings.API_V1_STR)
    application.include_router(jobs_router, prefix=settings.API_V1_STR)
    application.include_router(candidates_router, prefix=settings.API_V1_STR)
    application.include_router(applications_router, prefix=settings.API_V1_STR)
    application.include_router(analytics_router, prefix=settings.API_V1_STR)
    application.include_router(docs_router, prefix=settings.API_V1_STR)
    return application


app = create_application()
