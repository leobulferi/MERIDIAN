from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, field_validator

from meridian_backend.domain.models import (
    ALLOWED_CURRENCIES,
    ComplexityPreference,
    DrawdownReaction,
    EmploymentStability,
    ExperienceLevel,
    LossTolerance,
    RiskLevel,
)

_NON_NEGATIVE_MONEY_FIELDS = (
    "net_monthly_income",
    "essential_monthly_expenses",
    "emergency_fund_amount",
    "debts_total_amount",
    "initial_capital",
    "monthly_contribution",
)


class FinancialProfileRead(BaseModel):
    base_currency: str
    country: str | None
    age_range: str | None
    employment_stability: EmploymentStability | None
    net_monthly_income: float | None
    essential_monthly_expenses: float | None
    emergency_fund_amount: float | None
    has_debts: bool
    debts_total_amount: float | None
    debts_avg_rate_pct: float | None
    initial_capital: float | None
    monthly_contribution: float | None
    liquidity_needs_months: int | None
    horizon_years: int | None
    loss_tolerance: LossTolerance | None
    experience_level: ExperienceLevel | None
    drawdown_reaction: DrawdownReaction | None
    preferred_asset_classes: list[str]
    prohibited_asset_classes: list[str]
    complexity_preference: ComplexityPreference | None
    dividend_need: bool
    benchmark_preference: str | None
    completed: bool
    updated_at: datetime


class FinancialProfileUpdate(BaseModel):
    base_currency: str | None = None
    country: str | None = None
    age_range: str | None = None
    employment_stability: EmploymentStability | None = None
    net_monthly_income: float | None = None
    essential_monthly_expenses: float | None = None
    emergency_fund_amount: float | None = None
    has_debts: bool | None = None
    debts_total_amount: float | None = None
    debts_avg_rate_pct: float | None = None
    initial_capital: float | None = None
    monthly_contribution: float | None = None
    liquidity_needs_months: int | None = None
    horizon_years: int | None = None
    loss_tolerance: LossTolerance | None = None
    experience_level: ExperienceLevel | None = None
    drawdown_reaction: DrawdownReaction | None = None
    preferred_asset_classes: list[str] | None = None
    prohibited_asset_classes: list[str] | None = None
    complexity_preference: ComplexityPreference | None = None
    dividend_need: bool | None = None
    benchmark_preference: str | None = None
    completed: bool | None = None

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

    @field_validator(*_NON_NEGATIVE_MONEY_FIELDS)
    @classmethod
    def _validate_non_negative_money(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value

    @field_validator("debts_avg_rate_pct")
    @classmethod
    def _validate_rate(cls, value: float | None) -> float | None:
        if value is not None and not (0 <= value <= 100):
            raise ValueError("Rate must be between 0 and 100.")
        return value

    @field_validator("horizon_years", "liquidity_needs_months")
    @classmethod
    def _validate_non_negative_int(cls, value: int | None) -> int | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value


class ProfileInconsistency(BaseModel):
    """`code` is a stable identifier the frontend translates via i18n (IT/EN beginner
    explanations live in translation files, not hardcoded backend strings — CLAUDE.md §8).
    """

    code: str
    params: dict[str, float | int | str] = {}


class ProfileSummary(BaseModel):
    willingness: RiskLevel | None
    ability: RiskLevel | None
    required: RiskLevel | None
    proposed_liquidity_reserve: float | None
    inconsistencies: list[ProfileInconsistency]


class FinancialProfileWithSummary(FinancialProfileRead):
    summary: ProfileSummary


class GoalRead(BaseModel):
    id: int
    name: str
    target_amount: float
    target_date: date | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class GoalCreate(BaseModel):
    name: str
    target_amount: float
    target_date: date | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped

    @field_validator("target_amount")
    @classmethod
    def _validate_amount(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Target amount must be positive.")
        return value


class GoalUpdate(BaseModel):
    name: str | None = None
    target_amount: float | None = None
    target_date: date | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped

    @field_validator("target_amount")
    @classmethod
    def _validate_amount(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("Target amount must be positive.")
        return value
