"""Dashboard aggregation (Home v1). "Current value" uses real market prices where
available (Phase 3) via `valuation_service.value_position` — falling back to cost basis,
per-position, only when no price is computable, and always reflected honestly in
`value_basis`/`positions_without_market_data` rather than silently blended in as if equal
(CLAUDE.md §1/§4: never fabricate a number the system doesn't actually have).

Currency handling: totals/allocation charts that need a single comparable number only sum
amounts already in the portfolio's `base_currency`. Amounts in other currencies are never
silently summed in as if equal — they're reported separately
(`current_value_by_currency`), and `total_in_base_currency` is set to `None` with an
explanatory note when non-base-currency value exists, rather than fabricating a mixed-
currency total.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    Account,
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
from meridian_backend.domain.services import valuation_service
from meridian_backend.domain.services.portfolio_service import list_accounts
from meridian_backend.domain.services.transaction_service import to_transaction_read

_RECENT_TRANSACTIONS_LIMIT = 10


@dataclass
class ValuationTotals:
    """Shared position-valuation aggregation, computed once and reused by both the
    dashboard and the portfolio-analysis service — a single source of truth for "current
    value" so the two surfaces can never silently disagree.
    """

    accounts: list[Account]
    positions: list[Position]
    position_values: dict[int, float]  # position.id -> current value (market or cost)
    positions_with_market_data: int
    positions_without_market_data: int
    value_basis: str
    invested_by_currency: dict[str, float]
    current_value_by_currency: dict[str, float]
    unrealized_pnl_by_currency: dict[str, float]
    cash_by_currency: dict[str, float]
    total_in_base_currency: float | None
    total_in_base_currency_note: str | None


def compute_valuation_totals(session: Session, portfolio: Portfolio) -> ValuationTotals:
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

    invested_by_currency: dict[str, float] = defaultdict(float)
    current_value_by_currency: dict[str, float] = defaultdict(float)
    unrealized_pnl_by_currency: dict[str, float] = defaultdict(float)
    position_values: dict[int, float] = {}
    positions_with_market_data = 0
    positions_without_market_data = 0

    for position in positions:
        cost_basis = position.quantity * position.avg_cost
        invested_by_currency[position.currency] += cost_basis

        valuation = valuation_service.value_position(session, position)
        if valuation.market_value is not None:
            positions_with_market_data += 1
            current_value_by_currency[position.currency] += valuation.market_value
            unrealized_pnl_by_currency[position.currency] += valuation.unrealized_pnl or 0.0
            position_values[position.id] = valuation.market_value  # type: ignore[index]
        else:
            positions_without_market_data += 1
            current_value_by_currency[position.currency] += cost_basis
            position_values[position.id] = cost_basis  # type: ignore[index]

    if positions_with_market_data == 0:
        value_basis = "at_cost_awaiting_market_data"
    elif positions_without_market_data == 0:
        value_basis = "market_price"
    else:
        value_basis = "partial_market_price"

    cash_by_currency: dict[str, float] = defaultdict(float)
    for cash in cash_balances:
        cash_by_currency[cash.currency] += cash.balance

    base = portfolio.base_currency
    other_currencies = (set(current_value_by_currency) | set(cash_by_currency)) - {base}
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
        total_in_base_currency = current_value_by_currency.get(base, 0.0) + cash_by_currency.get(
            base, 0.0
        )
        total_in_base_note = None

    return ValuationTotals(
        accounts=accounts,
        positions=positions,
        position_values=position_values,
        positions_with_market_data=positions_with_market_data,
        positions_without_market_data=positions_without_market_data,
        value_basis=value_basis,
        invested_by_currency=dict(invested_by_currency),
        current_value_by_currency=dict(current_value_by_currency),
        unrealized_pnl_by_currency=dict(unrealized_pnl_by_currency),
        cash_by_currency=dict(cash_by_currency),
        total_in_base_currency=total_in_base_currency,
        total_in_base_currency_note=total_in_base_note,
    )


def build_dashboard(session: Session, portfolio: Portfolio) -> DashboardResponse:
    totals = compute_valuation_totals(session, portfolio)
    accounts = totals.accounts
    account_ids = [a.id for a in accounts]
    positions = totals.positions
    position_values = totals.position_values
    current_value_by_currency = totals.current_value_by_currency
    cash_by_currency = totals.cash_by_currency
    total_in_base_currency = totals.total_in_base_currency
    total_in_base_note = totals.total_in_base_currency_note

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

    base = portfolio.base_currency
    asset_class_totals: dict[str, float] = defaultdict(float)
    base_currency_value_total = current_value_by_currency.get(base, 0.0)
    for position in positions:
        if position.currency != base:
            continue
        instrument = session.get(Instrument, position.instrument_id)
        label = instrument.asset_class.value if instrument else "other"
        asset_class_totals[label] += position_values[position.id]  # type: ignore[index]

    allocation_by_asset_class = [
        AllocationSlice(
            label=label,
            value=value,
            currency=base,
            pct=(value / base_currency_value_total * 100) if base_currency_value_total else 0.0,
        )
        for label, value in sorted(asset_class_totals.items())
    ]

    total_value_all = sum(current_value_by_currency.values()) + sum(cash_by_currency.values())
    allocation_by_currency = [
        AllocationSlice(
            label=currency,
            value=current_value_by_currency.get(currency, 0.0)
            + cash_by_currency.get(currency, 0.0),
            currency=currency,
            pct=(
                (current_value_by_currency.get(currency, 0.0) + cash_by_currency.get(currency, 0.0))
                / total_value_all
                * 100
            )
            if total_value_all
            else 0.0,
        )
        for currency in sorted(set(current_value_by_currency) | set(cash_by_currency))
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
            CurrencyAmount(currency=c, amount=v)
            for c, v in sorted(totals.invested_by_currency.items())
        ],
        current_value_by_currency=[
            CurrencyAmount(currency=c, amount=v)
            for c, v in sorted(current_value_by_currency.items())
        ],
        total_unrealized_pnl_by_currency=[
            CurrencyAmount(currency=c, amount=v)
            for c, v in sorted(totals.unrealized_pnl_by_currency.items())
        ],
        value_basis=totals.value_basis,
        positions_with_market_data=totals.positions_with_market_data,
        positions_without_market_data=totals.positions_without_market_data,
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
