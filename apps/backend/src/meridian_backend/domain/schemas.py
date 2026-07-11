"""Pydantic API schemas (request/response shapes). Never table models — see CLAUDE.md §4:
domain storage models and HTTP-facing schemas are kept separate.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

from meridian_backend.domain.models import ALLOWED_CURRENCIES, Language, Theme


class ComponentStatus(BaseModel):
    status: Literal["ok", "error"]
    detail: str | None = None


class DatabaseStatus(BaseModel):
    status: Literal["ok", "error"]
    detail: str | None = None
    current_revision: str | None = None
    migration_head: str | None = None
    up_to_date: bool


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    app_version: str
    demo_mode: bool
    backend: ComponentStatus
    database: DatabaseStatus
    generated_at: datetime


class NetworkUrls(BaseModel):
    backend: str
    frontend: str


class DiagnosticsResponse(HealthResponse):
    environment: str
    low_resource_mode: bool
    python_version: str
    platform: str
    network: NetworkUrls
    iphone_access_hint: str


class UserSettingsRead(BaseModel):
    language: Language
    base_currency: str
    theme: Theme
    low_resource_mode: bool
    demo_mode: bool
    updated_at: datetime


class UserSettingsUpdate(BaseModel):
    language: Language | None = None
    base_currency: str | None = None
    theme: Theme | None = None
    low_resource_mode: bool | None = None
    demo_mode: bool | None = None

    @field_validator("base_currency")
    @classmethod
    def _validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.upper()
        if normalized not in ALLOWED_CURRENCIES:
            allowed = ", ".join(sorted(ALLOWED_CURRENCIES))
            raise ValueError(f"Unsupported base currency '{value}'. Allowed values: {allowed}.")
        return normalized
