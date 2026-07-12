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
    total_unrealized_pnl_by_currency: list[CurrencyAmount]
    value_basis: str
    """"market_price" if every position has a live/cached/demo price, "partial_market_price"
    if some do and some fall back to cost, "at_cost_awaiting_market_data" if none do."""
    positions_with_market_data: int
    positions_without_market_data: int

    total_in_base_currency: float | None
    total_in_base_currency_note: str | None
    """Non-null explanation when `total_in_base_currency` is null (e.g. mixed currencies)."""

    cash_by_currency: list[CurrencyAmount]
    allocation_by_asset_class: list[AllocationSlice]
    allocation_by_currency: list[AllocationSlice]
    goal_progress: list[GoalProgress]
    recent_transactions: list[TransactionRead]
    generated_at: datetime
