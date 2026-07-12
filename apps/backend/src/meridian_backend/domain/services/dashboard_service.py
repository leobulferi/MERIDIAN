"""Dashboard aggregation (Home v1). No market data exists until Phase 3, so
"current value" is always cost basis, honestly labeled (`value_basis`) — CLAUDE.md §1/§4:
never fabricate a number the system doesn't actually have.

Currency handling: totals/allocation charts that need a single comparable number only sum
amounts already in the portfolio's `base_currency`. Amounts in other currencies are never
silently summed in as if equal — they're reported separately
(`current_value_by_currency`), and `total_in_base_currency` is set to `None` with an
explanatory note when non-base-currency value exists, rather than fabricating a mixed-
currency total.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    CashBalance,
    Goal,
    Instrument,
    Portfolio,
    Position,
    Transaction,
)
from meridian_backend.domain.repository import get_or_create_user
from meridian_backend.domain.schemas.dashboard import (
    AllocationSlice,
    CurrencyAmount,
    DashboardResponse,
    GoalProgress,
)
from meridian_backend.domain.services.portfolio_service import list_accounts
from meridian_backend.domain.services.transaction_service import to_transaction_read

_RECENT_TRANSACTIONS_LIMIT = 10


def build_dashboard(session: Session, portfolio: Portfolio) -> DashboardResponse:
    accounts = list_accounts(session, portfolio.id)  # type: ignore[arg-type]
    account_ids = [a.id for a in accounts]

    positions = (
        list(session.exec(select(Position).where(Position.account_id.in_(account_ids))).all())  # type: ignore[attr-defined]
        if account_ids
        else []
    )
    cash_balances = (
        list(session.exec(select(CashBalance).where(CashBalance.account_id.in_(account_ids))).all())  # type: ignore[attr-defined]
        if account_ids
        else []
    )
    transactions = (
        list(
            session.exec(
                select(Transaction)
                .where(Transaction.account_id.in_(account_ids))  # type: ignore[attr-defined]
                .order_by(
                    Transaction.transacted_at.desc(),  # type: ignore[attr-defined]
                    Transaction.id.desc(),  # type: ignore[union-attr]
                )
                .limit(_RECENT_TRANSACTIONS_LIMIT)
            ).all()
        )
        if account_ids
        else []
    )

    invested_by_currency: dict[str, float] = defaultdict(float)
    for position in positions:
        invested_by_currency[position.currency] += position.quantity * position.avg_cost

    cash_by_currency: dict[str, float] = defaultdict(float)
    for cash in cash_balances:
        cash_by_currency[cash.currency] += cash.balance

    base = portfolio.base_currency
    other_currencies = (set(invested_by_currency) | set(cash_by_currency)) - {base}
    total_in_base_currency: float | None
    total_in_base_note: str | None
    if other_currencies:
        total_in_base_currency = None
        total_in_base_note = (
            "not_computable_mixed_currencies: this portfolio holds value in "
            f"{', '.join(sorted(other_currencies))} in addition to {base}; FX conversion "
            "is not available in v0.1, so a single total cannot be shown honestly."
        )
    else:
        total_in_base_currency = invested_by_currency.get(base, 0.0) + cash_by_currency.get(
            base, 0.0
        )
        total_in_base_note = None

    asset_class_totals: dict[str, float] = defaultdict(float)
    base_currency_invested_total = invested_by_currency.get(base, 0.0)
    for position in positions:
        if position.currency != base:
            continue
        instrument = session.get(Instrument, position.instrument_id)
        label = instrument.asset_class.value if instrument else "other"
        asset_class_totals[label] += position.quantity * position.avg_cost

    allocation_by_asset_class = [
        AllocationSlice(
            label=label,
            value=value,
            currency=base,
            pct=(value / base_currency_invested_total * 100)
            if base_currency_invested_total
            else 0.0,
        )
        for label, value in sorted(asset_class_totals.items())
    ]

    total_value_all = sum(invested_by_currency.values()) + sum(cash_by_currency.values())
    allocation_by_currency = [
        AllocationSlice(
            label=currency,
            value=invested_by_currency.get(currency, 0.0) + cash_by_currency.get(currency, 0.0),
            currency=currency,
            pct=(
                (invested_by_currency.get(currency, 0.0) + cash_by_currency.get(currency, 0.0))
                / total_value_all
                * 100
            )
            if total_value_all
            else 0.0,
        )
        for currency in sorted(set(invested_by_currency) | set(cash_by_currency))
    ]

    user = get_or_create_user(session)
    goals = list(session.exec(select(Goal).where(Goal.user_id == user.id)).all())
    goal_progress = [
        GoalProgress(
            goal_id=goal.id,  # type: ignore[arg-type]
            name=goal.name,
            target_amount=goal.target_amount,
            target_date=goal.target_date.isoformat() if goal.target_date else None,
            current_amount=total_in_base_currency or 0.0,
            pct=(
                min(100.0, (total_in_base_currency or 0.0) / goal.target_amount * 100)
                if goal.target_amount > 0
                else 0.0
            ),
        )
        for goal in goals
    ]

    has_data = bool(positions or transactions or any(v != 0 for v in cash_by_currency.values()))

    return DashboardResponse(
        portfolio_id=portfolio.id,  # type: ignore[arg-type]
        portfolio_name=portfolio.name,
        is_demo=portfolio.is_demo,
        base_currency=base,
        has_data=has_data,
        total_invested_by_currency=[
            CurrencyAmount(currency=c, amount=v) for c, v in sorted(invested_by_currency.items())
        ],
        current_value_by_currency=[
            CurrencyAmount(currency=c, amount=v) for c, v in sorted(invested_by_currency.items())
        ],
        value_basis="at_cost_awaiting_market_data",
        total_in_base_currency=total_in_base_currency,
        total_in_base_currency_note=total_in_base_note,
        cash_by_currency=[
            CurrencyAmount(currency=c, amount=v) for c, v in sorted(cash_by_currency.items())
        ],
        allocation_by_asset_class=allocation_by_asset_class,
        allocation_by_currency=allocation_by_currency,
        goal_progress=goal_progress,
        recent_transactions=[to_transaction_read(session, t) for t in transactions],
        generated_at=datetime.now(UTC),
    )
