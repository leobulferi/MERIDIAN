"""SQLModel table models for the tables needed in Phase 1.

A single implicit user is assumed throughout v0.1 (per CLAUDE.md §9, multi-user auth is
a post-v0.1 concern) — `User` still exists as its own row/table so `UserSettings` and
`AuditEvent` have a stable foreign key to grow into multi-user later without a rewrite.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


class Language(StrEnum):
    IT = "it"
    EN = "en"


class Theme(StrEnum):
    DARK = "dark"


# Beginner-investor-focused starting set; extend here as more base currencies are supported.
ALLOWED_CURRENCIES: frozenset[str] = frozenset({"EUR", "USD", "GBP", "CHF"})


class User(SQLModel, table=True):
    __tablename__ = "app_user"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class UserSettings(SQLModel, table=True):
    __tablename__ = "user_settings"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="app_user.id", unique=True, index=True)
    language: Language = Field(default=Language.IT)
    base_currency: str = Field(default="EUR")
    theme: Theme = Field(default=Theme.DARK)
    low_resource_mode: bool = Field(default=True)
    demo_mode: bool = Field(default=True)
    updated_at: datetime = Field(default_factory=utcnow)


class AuditEvent(SQLModel, table=True):
    __tablename__ = "audit_event"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)
    event_type: str
    details_json: str = Field(default="{}")
