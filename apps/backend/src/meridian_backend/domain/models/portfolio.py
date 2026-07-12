"""Portfolios and accounts. `Account.broker` is free-text metadata only (CLAUDE.md §6/§9) —
never credentials, never used to reach a real broker; "Scalable Capital" is just a label.
"""

from __future__ import annotations

from datetime import datetime

from sqlmodel import Field, SQLModel

from meridian_backend.domain.models.core import utcnow


class Portfolio(SQLModel, table=True):
    __tablename__ = "portfolio"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="app_user.id", index=True)
    name: str
    base_currency: str = Field(default="EUR")
    is_demo: bool = Field(default=False, index=True)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Account(SQLModel, table=True):
    __tablename__ = "account"

    id: int | None = Field(default=None, primary_key=True)
    portfolio_id: int = Field(foreign_key="portfolio.id", index=True)
    name: str
    broker: str | None = None
    currency: str = Field(default="EUR")
    allow_negative_cash: bool = Field(default=False)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
