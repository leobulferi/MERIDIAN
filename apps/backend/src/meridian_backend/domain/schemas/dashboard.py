from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from meridian_backend.domain.schemas.transaction import TransactionRead


class CurrencyAmount(BaseModel):
    currency: str
    amount: float


class AllocationSlice(BaseModel):
    label: str
    value: float
    currency: str
    pct: float


class GoalProgress(BaseModel):
    goal_id: int
    name: str
    target_amount: float
    target_date: str | None
    current_amount: float
    pct: float


class DashboardResponse(BaseModel):
    portfolio_id: int
    portfolio_name: str
    is_demo: bool
    base_currency: str
    has_data: bool

    total_invested_by_currency: list[CurrencyAmount]
    current_value_by_currency: list[CurrencyAmount]
    value_basis: str
    """Always "at_cost_awaiting_market_data" in v0.1 — no live prices until Phase 3."""

    total_in_base_currency: float | None
    total_in_base_currency_note: str | None
    """Non-null explanation when `total_in_base_currency` is null (e.g. mixed currencies)."""

    cash_by_currency: list[CurrencyAmount]
    allocation_by_asset_class: list[AllocationSlice]
    allocation_by_currency: list[AllocationSlice]
    goal_progress: list[GoalProgress]
    recent_transactions: list[TransactionRead]
    generated_at: datetime
