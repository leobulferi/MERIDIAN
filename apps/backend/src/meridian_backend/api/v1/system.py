from __future__ import annotations

import platform
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends
from sqlmodel import Session

from meridian_backend import __version__
from meridian_backend.config import get_settings
from meridian_backend.db.migrations import get_migration_status
from meridian_backend.db.session import get_engine, get_session
from meridian_backend.domain.repository import get_or_create_user_settings
from meridian_backend.domain.schemas import (
    ComponentStatus,
    DatabaseStatus,
    DiagnosticsResponse,
    HealthResponse,
    NetworkUrls,
)
from meridian_backend.network import get_lan_ip

router = APIRouter(prefix="/system", tags=["system"])


def _build_health(session: Session) -> HealthResponse:
    try:
        settings_row = get_or_create_user_settings(session)
        db_error: str | None = None
        demo_mode = settings_row.demo_mode
    except Exception as exc:  # database unreachable/corrupt — report, never crash health
        db_error = str(exc)
        demo_mode = True

    migration = get_migration_status(get_engine())
    database = DatabaseStatus(
        status="error" if db_error else "ok",
        detail=db_error,
        current_revision=migration.current_revision,
        migration_head=migration.head_revision,
        up_to_date=migration.up_to_date,
    )
    overall_status: Literal["ok", "degraded"] = (
        "ok" if database.status == "ok" and database.up_to_date else "degraded"
    )

    return HealthResponse(
        status=overall_status,
        app_version=__version__,
        demo_mode=demo_mode,
        backend=ComponentStatus(status="ok"),
        database=database,
        generated_at=datetime.now(UTC),
    )


@router.get("/health", response_model=HealthResponse)
def get_health(session: Session = Depends(get_session)) -> HealthResponse:
    return _build_health(session)


@router.get("/diagnostics", response_model=DiagnosticsResponse)
def get_diagnostics(session: Session = Depends(get_session)) -> DiagnosticsResponse:
    settings = get_settings()
    health = _build_health(session)
    settings_row = get_or_create_user_settings(session)
    lan_ip = get_lan_ip()

    return DiagnosticsResponse(
        **health.model_dump(),
        environment=settings.app_env,
        low_resource_mode=settings_row.low_resource_mode,
        python_version=platform.python_version(),
        platform=platform.platform(),
        network=NetworkUrls(
            backend=f"http://{lan_ip}:8000",
            frontend=f"http://{lan_ip}:5173",
        ),
        iphone_access_hint=(
            "Open the frontend URL on your iPhone while connected to the same "
            "Wi-Fi network as this computer. See docs/IPHONE_ACCESS.md."
        ),
    )
