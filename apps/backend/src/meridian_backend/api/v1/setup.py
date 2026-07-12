from __future__ import annotations

import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.models import AuditEvent
from meridian_backend.domain.repository import get_or_create_user_settings
from meridian_backend.domain.schemas import (
    FinancialProfileUpdate,
    FinancialProfileWithSummary,
    UserSettingsRead,
    UserSettingsUpdate,
)
from meridian_backend.domain.services.profile_service import (
    compute_summary,
    get_or_create_profile,
    list_goals,
    to_read_schema,
    update_profile,
)

router = APIRouter(prefix="/setup", tags=["setup"])


def _build_profile_response(session: Session) -> FinancialProfileWithSummary:
    profile = get_or_create_profile(session)
    goals = list_goals(session)
    return FinancialProfileWithSummary(
        **to_read_schema(profile).model_dump(),
        summary=compute_summary(profile, goals),
    )


@router.get("/profile", response_model=FinancialProfileWithSummary)
def read_profile(session: Session = Depends(get_session)) -> FinancialProfileWithSummary:
    return _build_profile_response(session)


@router.put("/profile", response_model=FinancialProfileWithSummary)
def write_profile(
    payload: FinancialProfileUpdate, session: Session = Depends(get_session)
) -> FinancialProfileWithSummary:
    update_profile(session, payload)
    return _build_profile_response(session)


@router.get("/settings", response_model=UserSettingsRead)
def read_settings(session: Session = Depends(get_session)) -> UserSettingsRead:
    row = get_or_create_user_settings(session)
    return UserSettingsRead.model_validate(row, from_attributes=True)


@router.put("/settings", response_model=UserSettingsRead)
def update_settings(
    payload: UserSettingsUpdate, session: Session = Depends(get_session)
) -> UserSettingsRead:
    row = get_or_create_user_settings(session)
    changes = payload.model_dump(exclude_unset=True)
    before = {field: jsonable_encoder(getattr(row, field)) for field in changes}

    for field, value in changes.items():
        setattr(row, field, value)
    row.updated_at = datetime.now(UTC)
    session.add(row)

    session.add(
        AuditEvent(
            event_type="settings_updated",
            details_json=json.dumps({"before": before, "after": jsonable_encoder(changes)}),
        )
    )
    session.commit()
    session.refresh(row)
    return UserSettingsRead.model_validate(row, from_attributes=True)
