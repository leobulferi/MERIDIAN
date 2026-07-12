"""Onboarding wizard backend: `FinancialProfile` + `Goal` CRUD, and the deterministic
willingness/ability/required-risk classification + inconsistency rules (CLAUDE.md Phase 2
§5). Every rule here is a simple, explainable heuristic — not a quant model (that's Phase
3+) — and is documented so the "why" behind each flag is traceable, per CLAUDE.md §1
("never fabricate") and §8 (every advanced concept must be explainable to a beginner).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import AuditEvent, FinancialProfile, Goal, RiskLevel
from meridian_backend.domain.models.profile import (
    DrawdownReaction,
    EmploymentStability,
    LossTolerance,
)
from meridian_backend.domain.repository import get_or_create_user
from meridian_backend.domain.schemas.profile import (
    FinancialProfileRead,
    FinancialProfileUpdate,
    GoalCreate,
    GoalUpdate,
    ProfileInconsistency,
    ProfileSummary,
)
from meridian_backend.errors import DomainError


def _csv_to_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item for item in value.split(",") if item]


def _list_to_csv(value: list[str] | None) -> str | None:
    if not value:
        return None
    return ",".join(value)


def get_or_create_profile(session: Session) -> FinancialProfile:
    user = get_or_create_user(session)
    profile = session.exec(
        select(FinancialProfile).where(FinancialProfile.user_id == user.id)
    ).first()
    if profile is None:
        profile = FinancialProfile(user_id=user.id)
        session.add(profile)
        session.commit()
        session.refresh(profile)
    return profile


def to_read_schema(profile: FinancialProfile) -> FinancialProfileRead:
    return FinancialProfileRead(
        base_currency=profile.base_currency,
        country=profile.country,
        age_range=profile.age_range,
        employment_stability=profile.employment_stability,
        net_monthly_income=profile.net_monthly_income,
        essential_monthly_expenses=profile.essential_monthly_expenses,
        emergency_fund_amount=profile.emergency_fund_amount,
        has_debts=profile.has_debts,
        debts_total_amount=profile.debts_total_amount,
        debts_avg_rate_pct=profile.debts_avg_rate_pct,
        initial_capital=profile.initial_capital,
        monthly_contribution=profile.monthly_contribution,
        liquidity_needs_months=profile.liquidity_needs_months,
        horizon_years=profile.horizon_years,
        loss_tolerance=profile.loss_tolerance,
        experience_level=profile.experience_level,
        drawdown_reaction=profile.drawdown_reaction,
        preferred_asset_classes=_csv_to_list(profile.preferred_asset_classes_csv),
        prohibited_asset_classes=_csv_to_list(profile.prohibited_asset_classes_csv),
        complexity_preference=profile.complexity_preference,
        dividend_need=profile.dividend_need,
        benchmark_preference=profile.benchmark_preference,
        completed=profile.completed,
        updated_at=profile.updated_at,
    )


def update_profile(session: Session, payload: FinancialProfileUpdate) -> FinancialProfile:
    profile = get_or_create_profile(session)
    changes = payload.model_dump(exclude_unset=True)
    before = {field: getattr(profile, _db_field(field)) for field in changes}

    for field, value in changes.items():
        if field == "preferred_asset_classes":
            profile.preferred_asset_classes_csv = _list_to_csv(value)
        elif field == "prohibited_asset_classes":
            profile.prohibited_asset_classes_csv = _list_to_csv(value)
        else:
            setattr(profile, field, value)
    profile.updated_at = datetime.now(UTC)
    session.add(profile)

    session.add(
        AuditEvent(
            event_type="profile_updated",
            details_json=json.dumps({"before": before, "after": changes}, default=str),
        )
    )
    session.commit()
    session.refresh(profile)
    return profile


def _db_field(schema_field: str) -> str:
    if schema_field == "preferred_asset_classes":
        return "preferred_asset_classes_csv"
    if schema_field == "prohibited_asset_classes":
        return "prohibited_asset_classes_csv"
    return schema_field


def list_goals(session: Session) -> list[Goal]:
    user = get_or_create_user(session)
    return list(
        session.exec(
            select(Goal).where(Goal.user_id == user.id).order_by(Goal.created_at)  # type: ignore[arg-type]
        ).all()
    )


def get_goal(session: Session, goal_id: int) -> Goal:
    user = get_or_create_user(session)
    goal = session.exec(select(Goal).where(Goal.id == goal_id, Goal.user_id == user.id)).first()
    if goal is None:
        raise DomainError("goal_not_found", f"Goal {goal_id} not found.")
    return goal


def create_goal(session: Session, payload: GoalCreate) -> Goal:
    user = get_or_create_user(session)
    goal = Goal(user_id=user.id, **payload.model_dump())
    session.add(goal)
    session.add(
        AuditEvent(
            event_type="goal_created", details_json=json.dumps(payload.model_dump(), default=str)
        )
    )
    session.commit()
    session.refresh(goal)
    return goal


def update_goal(session: Session, goal_id: int, payload: GoalUpdate) -> Goal:
    goal = get_goal(session, goal_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(goal, field, value)
    goal.updated_at = datetime.now(UTC)
    session.add(goal)
    session.add(
        AuditEvent(event_type="goal_updated", details_json=json.dumps(changes, default=str))
    )
    session.commit()
    session.refresh(goal)
    return goal


def delete_goal(session: Session, goal_id: int) -> None:
    goal = get_goal(session, goal_id)
    session.delete(goal)
    session.add(
        AuditEvent(event_type="goal_deleted", details_json=json.dumps({"goal_id": goal_id}))
    )
    session.commit()


# --- Summary: willingness / ability / required risk + inconsistencies + liquidity reserve ---

_UNSTABLE_EMPLOYMENT_RESERVE_MONTHS = 6
_STABLE_EMPLOYMENT_RESERVE_MONTHS = 3
_HIGH_INTEREST_DEBT_RATE_PCT = 8.0
_ADEQUATE_EMERGENCY_FUND_MONTHS = 3.0
_STRONG_EMERGENCY_FUND_MONTHS = 6.0


def _willingness(profile: FinancialProfile) -> RiskLevel | None:
    """Direct mapping from the user's stated loss tolerance — "willingness" is simply what
    the user says they're comfortable with, independent of whether they can afford it.
    """
    if profile.loss_tolerance is None:
        return None
    return RiskLevel(profile.loss_tolerance.value)


def _ability(profile: FinancialProfile) -> RiskLevel | None:
    """ "Ability" (capacity to bear risk) from objective factors: income stability, an
    adequate emergency fund, and absence of high-interest debt. None of these alone is
    decisive; each downgrades the score by one step from a MEDIUM baseline.
    """
    if profile.employment_stability is None and profile.essential_monthly_expenses is None:
        return None

    score = 1  # 0=LOW, 1=MEDIUM, 2=HIGH

    if profile.employment_stability == EmploymentStability.STABLE:
        score += 1
    elif profile.employment_stability == EmploymentStability.UNSTABLE:
        score -= 1

    if profile.essential_monthly_expenses and profile.essential_monthly_expenses > 0:
        months_covered = (profile.emergency_fund_amount or 0) / profile.essential_monthly_expenses
        if months_covered >= _STRONG_EMERGENCY_FUND_MONTHS:
            score += 1
        elif months_covered < _ADEQUATE_EMERGENCY_FUND_MONTHS:
            score -= 1

    if (
        profile.has_debts
        and profile.debts_avg_rate_pct is not None
        and profile.debts_avg_rate_pct >= _HIGH_INTEREST_DEBT_RATE_PCT
    ):
        score -= 1

    score = max(0, min(2, score))
    return (RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH)[score]


def _nearest_goal(goals: list[Goal]) -> Goal | None:
    dated = [g for g in goals if g.target_date is not None]
    if dated:
        return min(dated, key=lambda g: g.target_date)  # type: ignore[arg-type,return-value]
    return goals[0] if goals else None


def _required(profile: FinancialProfile, goals: list[Goal]) -> RiskLevel | None:
    """Rough, transparent heuristic: how much of the nearest goal's target is already
    covered by simple contributions (no assumed investment growth)? The bigger the
    shortfall, the more investment growth is *required* to reach it — this is not a real
    return projection (that needs quant modeling, out of scope until Phase 3/4); it is a
    deliberately simple, explainable proxy.
    """
    goal = _nearest_goal(goals)
    if goal is None or profile.horizon_years is None:
        return None

    initial = profile.initial_capital or 0.0
    monthly = profile.monthly_contribution or 0.0
    total_contributions = initial + monthly * 12 * profile.horizon_years

    if goal.target_amount <= 0:
        return None
    coverage_ratio = total_contributions / goal.target_amount

    if coverage_ratio >= 1.0:
        return RiskLevel.LOW
    if coverage_ratio >= 0.6:
        return RiskLevel.MEDIUM
    return RiskLevel.HIGH


def _inconsistencies(profile: FinancialProfile, goals: list[Goal]) -> list[ProfileInconsistency]:
    findings: list[ProfileInconsistency] = []

    no_emergency_fund = not profile.emergency_fund_amount or profile.emergency_fund_amount <= 0
    if no_emergency_fund and profile.loss_tolerance == LossTolerance.HIGH:
        findings.append(ProfileInconsistency(code="no_emergency_fund_high_risk_tolerance"))

    if (
        profile.has_debts
        and profile.debts_avg_rate_pct is not None
        and profile.debts_avg_rate_pct >= _HIGH_INTEREST_DEBT_RATE_PCT
        and (profile.initial_capital or 0) > 0
    ):
        findings.append(
            ProfileInconsistency(
                code="high_interest_debt_before_investing",
                params={"rate_pct": profile.debts_avg_rate_pct},
            )
        )

    if (
        profile.loss_tolerance == LossTolerance.HIGH
        and profile.drawdown_reaction == DrawdownReaction.SELL_ALL
    ):
        findings.append(ProfileInconsistency(code="stated_high_tolerance_but_would_sell_all"))

    goal = _nearest_goal(goals)
    if goal is not None and profile.horizon_years is not None:
        initial = profile.initial_capital or 0.0
        monthly = profile.monthly_contribution or 0.0
        total_contributions = initial + monthly * 12 * profile.horizon_years
        if goal.target_amount > 0 and total_contributions < 0.3 * goal.target_amount:
            findings.append(
                ProfileInconsistency(
                    code="contribution_far_below_goal",
                    params={"goal_name": goal.name},
                )
            )

    return findings


def _proposed_liquidity_reserve(profile: FinancialProfile) -> float | None:
    if profile.essential_monthly_expenses is None:
        return None
    months = (
        _UNSTABLE_EMPLOYMENT_RESERVE_MONTHS
        if profile.employment_stability
        in (EmploymentStability.UNSTABLE, EmploymentStability.VARIABLE)
        else _STABLE_EMPLOYMENT_RESERVE_MONTHS
    )
    target = profile.essential_monthly_expenses * months
    existing = profile.emergency_fund_amount or 0.0
    return max(0.0, target - existing)


def compute_summary(profile: FinancialProfile, goals: list[Goal]) -> ProfileSummary:
    return ProfileSummary(
        willingness=_willingness(profile),
        ability=_ability(profile),
        required=_required(profile, goals),
        proposed_liquidity_reserve=_proposed_liquidity_reserve(profile),
        inconsistencies=_inconsistencies(profile, goals),
    )
