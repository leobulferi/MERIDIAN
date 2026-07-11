from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine

from meridian_backend.config import Settings, get_settings


def _ensure_sqlite_dir(database_url: str) -> None:
    # sqlite:///relative/path or sqlite:////absolute/path
    path_part = database_url.removeprefix("sqlite:///")
    db_path = Path(path_part)
    db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_engine(settings: Settings | None = None) -> Engine:
    settings = settings or get_settings()
    if settings.is_sqlite:
        _ensure_sqlite_dir(settings.database_url)
        return create_engine(settings.database_url, connect_args={"check_same_thread": False})
    return create_engine(settings.database_url)


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine()) as session:
        yield session
