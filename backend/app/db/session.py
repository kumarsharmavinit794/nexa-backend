from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def _build_engine_kwargs() -> dict[str, object]:
    url = make_url(settings.DATABASE_URL)
    engine_kwargs: dict[str, object] = {"pool_pre_ping": True, "future": True}

    if url.get_backend_name() == "sqlite":
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    return engine_kwargs


engine = create_engine(settings.DATABASE_URL, **_build_engine_kwargs())
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
