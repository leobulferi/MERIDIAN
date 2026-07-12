"""Financial profile and goals — the onboarding wizard's output (CLAUDE.md Phase 2 §4-5).

All fields beyond `user_id` are optional/skippable: the wizard is meant to be completable
incrementally, and everything remains editable later in Settings.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel

from meridian_backend.domain.models.core import utcnow


class EmploymentStability(StrEnum):
    STABLE = "stable"
    VARIABLE = "variable"
    UNSTABLE = "unstable"


class LossTolerance(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ExperienceLevel(StrEnum):
    NONE = "none"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class DrawdownReaction(StrEnum):
    SELL_ALL = "sell_all"
    SELL_SOME = "sell_some"
    DO_NOTHING = "do_nothing"
    BUY_MORE = "buy_more"


class ComplexityPreference(StrEnum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    ADVANCED = "advanced"


class RiskLevel(StrEnum):
    """Used for the willingness / ability / required-risk classification (spec §5)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FinancialProfile(SQLModel, table=True):
    __tablename__ = "financial_profile"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="app_user.id", unique=True, index=True)

    base_currency: str = Field(default="EUR")
    country: str | None = None
    age_range: str | None = None  # e.g. "18-25", "26-35", "36-50", "51-65", "65+"
    employment_stability: EmploymentStability | None = None
    net_monthly_income: float | None = None
    essential_monthly_expenses: float | None = None
    emergency_fund_amount: float | None = None
    has_debts: bool = Field(default=False)
    debts_total_amount: float | None = None
    debts_avg_rate_pct: float | None = None
    initial_capital: float | None = None
    monthly_contribution: float | None = None
    liquidity_needs_months: int | None = None
    horizon_years: int | None = None
    loss_tolerance: LossTolerance | None = None
    experience_level: ExperienceLevel | None = None
    drawdown_reaction: DrawdownReaction | None = None
    preferred_asset_classes_csv: str | None = None
    prohibited_asset_classes_csv: str | None = None
    complexity_preference: ComplexityPreference | None = None
    dividend_need: bool = Field(default=False)
    benchmark_preference: str | None = None
    completed: bool = Field(default=False)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Goal(SQLModel, table=True):
    __tablename__ = "goal"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="app_user.id", index=True)
    name: str
    target_amount: float
    target_date: date | None = None
    notes: str | None = None

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
