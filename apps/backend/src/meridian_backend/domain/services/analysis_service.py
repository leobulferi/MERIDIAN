"""Portfolio analysis (CLAUDE.md Phase 4 §6/§7): performance since inception,
allocation, concentration, correlation clusters, risk metrics, and distance from goals —
built from real price history via `market_data_service`, never fabricated. Every block
degrades honestly to `NotComputable`/`None` + a reason when its inputs don't support a
real answer; nothing here changes what's already computed by `dashboard_service` (this
module reuses `compute_valuation_totals` rather than recomputing "current value").

Conventions (see docs/QUANT_MODELS.md):
- History window is capped at `HISTORY_WINDOW_DAYS` (CLAUDE.md §3: bounded, small data
  windows for the 2019 MacBook target).
- Risk metrics use *today's* position weights applied statically to each position's
  historical daily returns — a static-current-weight approximation, not a
  historically-rebalanced index (v0.1 doesn't store historical weight snapshots).
- Only base-currency positions participate in weights/concentration/risk metrics, for
  the same reason `dashboard_service` never blends currencies into one total: there is
  no FX conversion in v0.1.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    CapabilityStatus,
    Goal,
    Instrument,
    Portfolio,
    Transaction,
    TransactionType,
)
from meridian_backend.domain.repository import get_or_create_user
from meridian_backend.domain.schemas.analysis import (
    ConcentrationMetrics,
    CorrelationCluster,
    GoalDistance,
    NotComputableItem,
    PerformanceSinceInception,
    PortfolioAnalysis,
    PositionDiagnostic,
    RiskMetrics,
)
from meridian_backend.domain.schemas.dashboard import AllocationSlice
from meridian_backend.domain.services import instrument_service, market_data_service
from meridian_backend.domain.services.dashboard_service import compute_valuation_totals
from meridian_backend.domain.services.profile_service import get_or_create_profile
from meridian_backend.errors import DomainError
from meridian_backend.quant import returns as quant_returns
from meridian_backend.quant import risk as quant_risk
from meridian_backend.quant import xirr as quant_xirr
from meridian_backend.quant.indicators import max_drawdown, realized_volatility
from meridian_backend.quant.types import NotComputable

HISTORY_WINDOW_DAYS = 252  # ~1 trading year — bounded per CLAUDE.md §3
TOP_N_CONCENTRATION = 3
CORRELATION_CLUSTER_THRESHOLD = 0.7
MIN_POSITIONS_FOR_PORTFOLIO_RISK = 2
ASSUMED_ANNUAL_RETURN_PCT = 4.0
"""A documented, conservative, fixed assumption for goal projections — NOT derived from
the user's own portfolio (which would overstate confidence in a self-referential way)
and NOT a forecast. See docs/QUANT_MODELS.md."""


def _position_symbol_and_history(
    session: Session, instrument: Instrument
) -> tuple[str, list[float], list[float], float] | None:
    """Returns (symbol, closes, dates_as_ordinals, avg_quality_score) or None if this
    instrument has no ticker or no usable history — the caller records why.
    """
    if instrument.capability_status not in (CapabilityStatus.FULL, CapabilityStatus.PARTIAL):
        return None
    ticker = instrument_service.get_ticker_symbol(session, instrument.id)  # type: ignore[arg-type]
    if ticker is None:
        return None
    try:
        history = market_data_service.get_history(
            session, ticker, instrument.currency, HISTORY_WINDOW_DAYS
        )
    except DomainError:
        return None
    if len(history.bars) < 2:
        return None
    closes = [bar.close for bar in history.bars]
    return ticker, closes, [], history.provenance.quality_score


def _performance_since_inception(
    session: Session, account_ids: list[int], base_currency: str, total_in_base: float | None
) -> PerformanceSinceInception:
    method = "money_weighted_xirr"
    if total_in_base is None:
        return PerformanceSinceInception(
            method=method,
            not_computable_reason=(
                "mixed_currency_or_fx_unavailable: current value can't be expressed as a "
                "single base-currency number (see dashboard note), so XIRR can't add a "
                "final cash flow honestly."
            ),
        )
    if not account_ids:
        return PerformanceSinceInception(method=method, not_computable_reason="no_accounts")
    flows = session.exec(
        select(Transaction).where(
            Transaction.account_id.in_(account_ids),  # type: ignore[attr-defined]
            Transaction.type.in_([TransactionType.DEPOSIT, TransactionType.WITHDRAWAL]),  # type: ignore[attr-defined]
            Transaction.currency == base_currency,
        )
    ).all()
    cash_flows: list[tuple[date, float]] = []
    for txn in flows:
        sign = -1.0 if txn.type == TransactionType.DEPOSIT else 1.0
        cash_flows.append((txn.transacted_at, sign * abs(txn.amount)))
    if not cash_flows:
        return PerformanceSinceInception(
            method=method,
            not_computable_reason="no_external_cash_flows: no deposit/withdrawal "
            "transactions recorded in the base currency.",
        )
    cash_flows.append((datetime.now(UTC).date(), total_in_base))
    result = quant_xirr.xirr(cash_flows)
    if isinstance(result, NotComputable):
        return PerformanceSinceInception(
            method=method, not_computable_reason=f"xirr_{result.reason}"
        )
    return PerformanceSinceInception(method=method, annualized_return_pct=result * 100)


def _goal_distance(
    profile_monthly_contribution: float | None, goals: list[Goal], current_value: float | None
) -> list[GoalDistance]:
    out: list[GoalDistance] = []
    monthly_rate = ASSUMED_ANNUAL_RETURN_PCT / 100 / 12
    today = datetime.now(UTC).date()
    for goal in goals:
        if current_value is None:
            out.append(
                GoalDistance(
                    goal_id=goal.id,  # type: ignore[arg-type]
                    name=goal.name,
                    target_amount=goal.target_amount,
                    target_date=goal.target_date.isoformat() if goal.target_date else None,
                    assumed_annual_return_pct=ASSUMED_ANNUAL_RETURN_PCT,
                    not_computable_reason="current_value_not_computable",
                )
            )
            continue
        if goal.target_date is None or goal.target_date <= today:
            out.append(
                GoalDistance(
                    goal_id=goal.id,  # type: ignore[arg-type]
                    name=goal.name,
                    target_amount=goal.target_amount,
                    target_date=goal.target_date.isoformat() if goal.target_date else None,
                    assumed_annual_return_pct=ASSUMED_ANNUAL_RETURN_PCT,
                    not_computable_reason="no_future_target_date",
                )
            )
            continue
        months = max(
            1,
            (goal.target_date.year - today.year) * 12 + (goal.target_date.month - today.month),
        )
        monthly_contribution = profile_monthly_contribution or 0.0
        projected = current_value * (1 + monthly_rate) ** months
        if monthly_rate > 0:
            projected += monthly_contribution * (((1 + monthly_rate) ** months - 1) / monthly_rate)
        else:
            projected += monthly_contribution * months
        gap = goal.target_amount - projected
        if projected >= goal.target_amount * 1.05:
            status = "ahead"
        elif projected >= goal.target_amount * 0.95:
            status = "on_track"
        else:
            status = "behind"
        out.append(
            GoalDistance(
                goal_id=goal.id,  # type: ignore[arg-type]
                name=goal.name,
                target_amount=goal.target_amount,
                target_date=goal.target_date.isoformat(),
                projected_value=projected,
                assumed_annual_return_pct=ASSUMED_ANNUAL_RETURN_PCT,
                status=status,
                gap_amount=gap,
            )
        )
    return out


def build_portfolio_analysis(session: Session, portfolio: Portfolio) -> PortfolioAnalysis:
    totals = compute_valuation_totals(session, portfolio)
    base = portfolio.base_currency
    not_computable: list[NotComputableItem] = []

    base_positions = [p for p in totals.positions if p.currency == base]
    base_value_total = sum(
        totals.position_values[p.id] for p in base_positions if p.id in totals.position_values
    )

    # --- allocation by asset class (mirrors dashboard, base-currency only) ---
    asset_class_totals: dict[str, float] = {}
    for position in base_positions:
        instrument = session.get(Instrument, position.instrument_id)
        label = instrument.asset_class.value if instrument else "other"
        contribution = totals.position_values.get(position.id, 0.0)  # type: ignore[arg-type]
        asset_class_totals[label] = asset_class_totals.get(label, 0.0) + contribution
    allocation_by_asset_class = [
        AllocationSlice(
            label=label,
            value=value,
            currency=base,
            pct=(value / base_value_total * 100) if base_value_total else 0.0,
        )
        for label, value in sorted(asset_class_totals.items())
    ]

    # --- per-position weights, history, diagnostics ---
    weights: list[float] = []
    returns_by_symbol: dict[str, list[float]] = {}
    quality_scores: list[float] = []
    position_diagnostics: list[PositionDiagnostic] = []

    for position in base_positions:
        value = totals.position_values.get(position.id)  # type: ignore[arg-type]
        weight_pct = (
            (value / base_value_total * 100) if value is not None and base_value_total else None
        )
        if weight_pct is not None:
            weights.append(weight_pct / 100)

        instrument = session.get(Instrument, position.instrument_id)
        instrument_name = instrument.name if instrument else "?"
        if instrument is None:
            position_diagnostics.append(
                PositionDiagnostic(
                    position_id=position.id,  # type: ignore[arg-type]
                    instrument_name=instrument_name,
                    weight_pct=weight_pct,
                    not_computable_reason="instrument_not_found",
                )
            )
            continue

        found = _position_symbol_and_history(session, instrument)
        if found is None:
            position_diagnostics.append(
                PositionDiagnostic(
                    position_id=position.id,  # type: ignore[arg-type]
                    instrument_name=instrument_name,
                    weight_pct=weight_pct,
                    not_computable_reason="no_ticker_or_history",
                )
            )
            continue

        symbol, closes, _dates, quality = found
        period_returns = quant_returns.simple_returns(closes)
        if isinstance(period_returns, NotComputable):
            position_diagnostics.append(
                PositionDiagnostic(
                    position_id=position.id,  # type: ignore[arg-type]
                    instrument_name=instrument_name,
                    weight_pct=weight_pct,
                    not_computable_reason=period_returns.reason,
                )
            )
            continue

        returns_by_symbol[f"{instrument_name} ({symbol})"] = period_returns
        quality_scores.append(quality)
        vol = realized_volatility(period_returns)
        position_diagnostics.append(
            PositionDiagnostic(
                position_id=position.id,  # type: ignore[arg-type]
                instrument_name=instrument_name,
                weight_pct=weight_pct,
                volatility_pct=(vol * 100) if not isinstance(vol, NotComputable) else None,
            )
        )

    # --- concentration ---
    if weights:
        top_n = quant_risk.concentration_top_n(weights, TOP_N_CONCENTRATION)
        hhi_value = quant_risk.hhi(weights)
        concentration = ConcentrationMetrics(
            top_n=TOP_N_CONCENTRATION,
            top_n_weight_pct=(top_n * 100) if not isinstance(top_n, NotComputable) else None,
            hhi=hhi_value if not isinstance(hhi_value, NotComputable) else None,
        )
    else:
        concentration = ConcentrationMetrics(
            top_n=TOP_N_CONCENTRATION, not_computable_reason="no_positions_with_computable_value"
        )
        not_computable.append(
            NotComputableItem(metric="concentration", reason="no_positions_with_computable_value")
        )

    # --- correlation clusters ---
    correlation_clusters: list[CorrelationCluster] = []
    if len(returns_by_symbol) >= 2:
        lengths = {len(v) for v in returns_by_symbol.values()}
        if len(lengths) == 1:
            corr = quant_risk.correlation_matrix(returns_by_symbol)
            if not isinstance(corr, NotComputable):
                clusters = quant_risk.correlation_clusters(corr, CORRELATION_CLUSTER_THRESHOLD)
                correlation_clusters = [
                    CorrelationCluster(members=c) for c in clusters if len(c) > 1
                ]

    # --- portfolio risk metrics (static current-weight approximation) ---
    covered_symbols = list(returns_by_symbol.keys())
    if len(covered_symbols) >= MIN_POSITIONS_FOR_PORTFOLIO_RISK and len(weights) == len(
        base_positions
    ):
        min_len = min(len(v) for v in returns_by_symbol.values())
        aligned_weights = weights[: len(covered_symbols)]
        weight_sum = sum(aligned_weights) or 1.0
        normalized_weights = [w / weight_sum for w in aligned_weights]
        portfolio_returns = [
            sum(
                normalized_weights[i] * returns_by_symbol[sym][-min_len:][t]
                for i, sym in enumerate(covered_symbols)
            )
            for t in range(min_len)
        ]
        vol = realized_volatility(portfolio_returns)
        sharpe = quant_risk.sharpe_ratio(portfolio_returns)
        sortino = quant_risk.sortino_ratio(portfolio_returns)
        ann_return = quant_returns.annualized_return(portfolio_returns, 252)
        prices_from_returns = [1.0]
        for r in portfolio_returns:
            prices_from_returns.append(prices_from_returns[-1] * (1 + r))
        mdd = max_drawdown(prices_from_returns)
        calmar = (
            quant_risk.calmar_ratio(ann_return, mdd)
            if not isinstance(ann_return, NotComputable) and not isinstance(mdd, NotComputable)
            else NotComputable(reason="inputs_not_computable")
        )
        var95 = quant_risk.historical_var(portfolio_returns, 0.95)
        es95 = quant_risk.expected_shortfall(portfolio_returns, 0.95)
        risk_metrics = RiskMetrics(
            window_days=min_len,
            positions_covered=len(covered_symbols),
            positions_excluded=len(base_positions) - len(covered_symbols),
            volatility_pct=(vol * 100) if not isinstance(vol, NotComputable) else None,
            sharpe=sharpe if not isinstance(sharpe, NotComputable) else None,
            sortino=sortino if not isinstance(sortino, NotComputable) else None,
            calmar=calmar if not isinstance(calmar, NotComputable) else None,
            max_drawdown_pct=(mdd * 100) if not isinstance(mdd, NotComputable) else None,
            historical_var_95_pct=(var95 * 100) if not isinstance(var95, NotComputable) else None,
            expected_shortfall_95_pct=(es95 * 100) if not isinstance(es95, NotComputable) else None,
        )
    else:
        risk_metrics = RiskMetrics(
            window_days=0,
            positions_covered=len(covered_symbols),
            positions_excluded=len(base_positions) - len(covered_symbols),
            not_computable_reason=f"need_at_least_{MIN_POSITIONS_FOR_PORTFOLIO_RISK}_positions_with_history",
        )
        not_computable.append(
            NotComputableItem(metric="risk_metrics", reason="insufficient_positions_with_history")
        )

    # --- performance since inception ---
    performance = _performance_since_inception(
        session,
        [a.id for a in totals.accounts if a.id is not None],
        base,
        totals.total_in_base_currency,
    )
    if performance.not_computable_reason:
        not_computable.append(
            NotComputableItem(
                metric="performance_since_inception", reason=performance.not_computable_reason
            )
        )

    # --- goal distance ---
    user = get_or_create_user(session)
    profile = get_or_create_profile(session)
    goals = list(session.exec(select(Goal).where(Goal.user_id == user.id)).all())
    goal_distance = _goal_distance(
        profile.monthly_contribution, goals, totals.total_in_base_currency
    )

    # --- data quality summary ---
    if quality_scores:
        avg_quality = sum(quality_scores) / len(quality_scores)
        if avg_quality >= 0.8:
            label = "good"
        elif avg_quality >= 0.5:
            label = "degraded"
        else:
            label = "poor"
    else:
        avg_quality = None
        label = "unknown"

    return PortfolioAnalysis(
        portfolio_id=portfolio.id,  # type: ignore[arg-type]
        generated_at=datetime.now(UTC),
        data_quality_score=avg_quality,
        data_quality_label=label,
        performance_since_inception=performance,
        allocation_by_asset_class=allocation_by_asset_class,
        concentration=concentration,
        correlation_clusters=correlation_clusters,
        risk=risk_metrics,
        goal_distance=goal_distance,
        positions=position_diagnostics,
        not_computable=not_computable,
    )
