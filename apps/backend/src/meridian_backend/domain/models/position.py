"""Positions are the current-holdings snapshot per (account, instrument). They can be set
directly (manual entry) or maintained incrementally by `TransactionService` — both paths
go through `PositionService` so the weighted-average cost-basis math lives in one place
(CLAUDE.md §1: derived quantities computed in domain services, never in routes or React).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlmodel import Field, SQLModel, UniqueConstraint

from meridian_backend.domain.models.core import utcnow


class Position(SQLModel, table=True):
    __tablename__ = "position"
    __table_args__ = (
        UniqueConstraint("account_id", "instrument_id", name="uq_position_account_instrument"),
    )

    id: int | None = Field(default=None, primary_key=True)
    account_id: int = Field(foreign_key="account.id", index=True)
    instrument_id: int = Field(foreign_key="instrument.id", index=True)
    quantity: float
    avg_cost: float  # per-unit cost basis in `currency`, fees allocated in
    currency: str
    opened_at: date | None = None
    notes: str | None = None

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
