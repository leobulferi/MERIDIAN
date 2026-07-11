from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def temp_db_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[str, None, None]:
    """Point the app at an isolated, empty SQLite file for the duration of one test."""
    db_path = tmp_path / "test.db"
    url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("MERIDIAN_DATABASE_URL", url)

    from meridian_backend.config import get_settings
    from meridian_backend.db.session import get_engine

    get_settings.cache_clear()
    get_engine.cache_clear()

    yield url

    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def migrated_db(temp_db_url: str) -> str:
    """Run real Alembic migrations (up from empty) against the temp database."""
    from alembic import command

    from meridian_backend.db.migrations import get_alembic_config

    command.upgrade(get_alembic_config(), "head")
    return temp_db_url


@pytest.fixture
def client(migrated_db: str) -> Generator[TestClient, None, None]:
    from meridian_backend.app import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
