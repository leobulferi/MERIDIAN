"""Decision engine orchestration (CLAUDE.md Phase 4 §9-§11): the only layer that touches
the database/providers on the decisions side — it fetches data, calls the pure
`meridian_backend.decisions` model/ensemble functions, and persists the result. Runs
on-demand only ("Analyze my portfolio"), never on a scheduler (out of scope for v0.1).

Scope: only `CapabilityStatus.FULL` instruments (equities/ETFs) held in the portfolio's
own base currency are analyzed — no watchlist/screener exists in v0.1, so decisions can
only ever be about instruments already in the portfolio (CLAUDE.md Phase 4 plan,
Assumptions).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from meridian_backend.decisions import ensemble as decision_ensemble
from meridian_backend.decisions import models as decision_models
from meridian_backend.decisions.types import DecisionResult, EvidenceItem
from meridian_backend.domain.models import CapabilityStatus, Instrument, Portfolio, Position
from meridian_backend.domain.models.decision import (
    Decision,
    DecisionAction,
    DecisionEvidence,
    EvidenceKind,
)
from meridian_backend.domain.models.profile import RiskLevel
from meridian_backend.domain.schemas.decision import (
    DecisionConfidenceSchema,
    DecisionRead,
    EvidenceItemSchema,
    GenerateDecisionsResponse,
    UnsupportedInstrument,
)
from meridian_backend.domain.services import instrument_service, market_data_service
from meridian_backend.domain.services.dashboard_service import compute_valuation_totals
from meridian_backend.domain.services.profile_service import (
    compute_summary,
    get_or_create_profile,
    list_goals,
)
from meridian_backend.errors import DomainError
from meridian_backend.providers.base import ProviderError
from meridian_backend.quant.indicators import atr as compute_atr
from meridian_backend.quant.types import NotComputable

HISTORY_WINDOW_DAYS = 252
STALE_FRESHNESS = {"demo", "simulated", "cached"}
WEIGHT_CAP_BY_RISK_LEVEL: dict[RiskLevel, float] = {
    RiskLevel.LOW: 5.0,
    RiskLevel.MEDIUM: 8.0,
    RiskLevel.HIGH: 12.0,
}
DEFAULT_WEIGHT_CAP_PCT = 5.0  # conservative default when the profile is incomplete


@dataclass
class _AnalysisInputs:
    position: Position
    instrument: Instrument
    symbol: str
    current_price: float
    current_weight_pct: float | None
    quote_freshness: str
    quote_quality_score: float
    quote_source_type: str
    atr_value: float | None
    trend: object
    momentum: object
    volatility: object
    portfolio_fit: object
    data_confidence: object


def _gather_for_position(
    session: Session,
    position: Position,
    current_weight_pct: float | None,
    weight_cap_pct: float,
) -> _AnalysisInputs | None:
    instrument = session.get(Instrument, position.instrument_id)
    if instrument is None or instrument.capability_status != CapabilityStatus.FULL:
        return None
    ticker = instrument_service.get_ticker_symbol(session, position.instrument_id)
    if ticker is None:
        return None
    try:
        quote = market_data_service.get_quote(session, ticker, position.currency)
        history = market_data_service.get_history(
            session, ticker, position.currency, HISTORY_WINDOW_DAYS
        )
    except (DomainError, ProviderError):
        return None
    if len(history.bars) < 2:
        return None

    closes = [bar.close for bar in history.bars]
    highs = [bar.high for bar in history.bars]
    lows = [bar.low for bar in history.bars]
    atr_series = compute_atr(highs, lows, closes, window=14)
    atr_value = atr_series[-1] if not isinstance(atr_series, NotComputable) else None

    trend = decision_models.trend_model(closes)
    momentum = decision_models.momentum_model(closes)
    volatility = decision_models.volatility_state_model(closes)
    portfolio_fit = decision_models.portfolio_fit_model(current_weight_pct, weight_cap_pct)
    data_confidence = decision_models.data_confidence_model(
        quote.provenance.freshness, quote.provenance.quality_score, quote.provenance.source_type
    )

    return _AnalysisInputs(
        position=position,
        instrument=instrument,
        symbol=ticker,
        current_price=quote.price,
        current_weight_pct=current_weight_pct,
        quote_freshness=quote.provenance.freshness,
        quote_quality_score=quote.provenance.quality_score,
        quote_source_type=quote.provenance.source_type,
        atr_value=atr_value,
        trend=trend,
        momentum=momentum,
        volatility=volatility,
        portfolio_fit=portfolio_fit,
        data_confidence=data_confidence,
    )


def _evidence_rows(decision_id: int, result: DecisionResult) -> list[DecisionEvidence]:
    def _mk(kind: EvidenceKind, item: EvidenceItem) -> DecisionEvidence:
        return DecisionEvidence(
            decision_id=decision_id,
            kind=kind,
            code=item.code,
            params_json=json.dumps(dict(item.params)),
        )

    rows: list[DecisionEvidence] = []
    for item in result.supporting_evidence:
        rows.append(_mk(EvidenceKind.SUPPORTING, item))
    for item in result.contrary_evidence:
        rows.append(_mk(EvidenceKind.CONTRARY, item))
    for item in result.major_risks:
        rows.append(_mk(EvidenceKind.RISK, item))
    for item in result.assumptions:
        rows.append(_mk(EvidenceKind.ASSUMPTION, item))
    for item in result.invalidation_conditions:
        rows.append(_mk(EvidenceKind.INVALIDATION, item))
    return rows


def generate_decisions(session: Session, portfolio: Portfolio) -> GenerateDecisionsResponse:
    totals = compute_valuation_totals(session, portfolio)
    base = portfolio.base_currency
    base_positions = [p for p in totals.positions if p.currency == base]
    portfolio_total_value = totals.total_in_base_currency

    profile = get_or_create_profile(session)
    available_budget = profile.monthly_contribution
    summary = compute_summary(profile, list_goals(session))
    weight_cap_pct = (
        WEIGHT_CAP_BY_RISK_LEVEL[summary.required]
        if summary.required is not None
        else DEFAULT_WEIGHT_CAP_PCT
    )

    unsupported: list[UnsupportedInstrument] = []
    decision_reads: list[DecisionRead] = []

    for position in base_positions:
        instrument = session.get(Instrument, position.instrument_id)
        instrument_name = instrument.name if instrument else "?"
        if instrument is None:
            continue
        if instrument.capability_status != CapabilityStatus.FULL:
            unsupported.append(
                UnsupportedInstrument(
                    instrument_id=position.instrument_id,
                    instrument_name=instrument_name,
                    reason=f"unsupported_asset_class:{instrument.asset_class.value}",
                )
            )
            continue

        value = totals.position_values.get(position.id)  # type: ignore[arg-type]
        current_weight_pct = (
            (value / portfolio_total_value * 100)
            if value is not None and portfolio_total_value
            else None
        )

        inputs = _gather_for_position(session, position, current_weight_pct, weight_cap_pct)
        if inputs is None:
            unsupported.append(
                UnsupportedInstrument(
                    instrument_id=position.instrument_id,
                    instrument_name=instrument_name,
                    reason="no_ticker_or_market_data",
                )
            )
            continue

        is_demo = portfolio.is_demo or inputs.quote_freshness == "demo"
        is_stale = inputs.quote_freshness in STALE_FRESHNESS or inputs.quote_source_type == "cache"

        result = decision_ensemble.combine(
            trend=inputs.trend,  # type: ignore[arg-type]
            momentum=inputs.momentum,  # type: ignore[arg-type]
            volatility=inputs.volatility,  # type: ignore[arg-type]
            portfolio_fit=inputs.portfolio_fit,  # type: ignore[arg-type]
            data_confidence=inputs.data_confidence,  # type: ignore[arg-type]
            current_weight_pct=inputs.current_weight_pct,
            current_price=inputs.current_price,
            atr=inputs.atr_value,
            is_demo_or_stale=is_demo or is_stale,
            history_window_days=HISTORY_WINDOW_DAYS,
            available_budget=available_budget,
            available_budget_currency=base if available_budget is not None else None,
            max_position_fraction_pct=weight_cap_pct,
            portfolio_total_value=portfolio_total_value,
        )

        snapshot = {
            "symbol": inputs.symbol,
            "current_price": inputs.current_price,
            "atr": inputs.atr_value,
            "quote_freshness": inputs.quote_freshness,
            "quote_quality_score": inputs.quote_quality_score,
            "current_weight_pct": inputs.current_weight_pct,
            "portfolio_total_value": portfolio_total_value,
            "available_budget": available_budget,
        }

        decision = Decision(
            portfolio_id=portfolio.id,
            position_id=position.id,
            instrument_id=position.instrument_id,
            action=DecisionAction(result.action.lower()),
            current_weight_pct=result.current_weight_pct,
            target_weight_pct=result.target_weight_pct,
            indicative_amount=result.indicative_amount,
            indicative_amount_currency=result.indicative_amount_currency,
            indicative_amount_not_computable_reason=result.indicative_amount_not_computable_reason,
            entry_price_low=result.entry_price_low,
            entry_price_high=result.entry_price_high,
            horizon=result.horizon,
            review_date=(datetime.now(UTC) + timedelta(days=result.review_after_days)).date(),
            confidence_overall=result.confidence.overall,
            confidence_data_quality=result.confidence.data_quality,
            confidence_model_agreement=result.confidence.model_agreement,
            confidence_portfolio_fit=result.confidence.portfolio_fit,
            combined_score=result.combined_score,
            freshness=inputs.quote_freshness,
            is_demo=is_demo,
            model_version=decision_ensemble.ENSEMBLE_MODEL_VERSION,
            inputs_snapshot_json=json.dumps(snapshot, default=str),
        )
        session.add(decision)
        session.flush()
        for row in _evidence_rows(decision.id, result):  # type: ignore[arg-type]
            session.add(row)

        decision_reads.append(_to_decision_read(decision, instrument_name, result))

    session.commit()
    return GenerateDecisionsResponse(
        decisions=decision_reads, unsupported=unsupported, generated_at=datetime.now(UTC)
    )


def _to_decision_read(
    decision: Decision, instrument_name: str, result: DecisionResult
) -> DecisionRead:
    return DecisionRead(
        id=decision.id,  # type: ignore[arg-type]
        portfolio_id=decision.portfolio_id,
        position_id=decision.position_id,
        instrument_id=decision.instrument_id,
        instrument_name=instrument_name,
        action=decision.action.value,
        current_weight_pct=decision.current_weight_pct,
        target_weight_pct=decision.target_weight_pct,
        indicative_amount=decision.indicative_amount,
        indicative_amount_currency=decision.indicative_amount_currency,
        indicative_amount_not_computable_reason=decision.indicative_amount_not_computable_reason,
        entry_price_low=decision.entry_price_low,
        entry_price_high=decision.entry_price_high,
        horizon=decision.horizon,
        review_date=decision.review_date,
        confidence=DecisionConfidenceSchema(
            overall=decision.confidence_overall,
            data_quality=decision.confidence_data_quality,
            model_agreement=decision.confidence_model_agreement,
            portfolio_fit=decision.confidence_portfolio_fit,
        ),
        combined_score=decision.combined_score,
        freshness=decision.freshness,
        is_demo=decision.is_demo,
        model_version=decision.model_version,
        supporting_evidence=[
            EvidenceItemSchema(code=i.code, params=dict(i.params))
            for i in result.supporting_evidence
        ],
        contrary_evidence=[
            EvidenceItemSchema(code=i.code, params=dict(i.params)) for i in result.contrary_evidence
        ],
        major_risks=[
            EvidenceItemSchema(code=i.code, params=dict(i.params)) for i in result.major_risks
        ],
        invalidation_conditions=[
            EvidenceItemSchema(code=i.code, params=dict(i.params))
            for i in result.invalidation_conditions
        ],
        assumptions=[
            EvidenceItemSchema(code=i.code, params=dict(i.params)) for i in result.assumptions
        ],
        dismissed=decision.dismissed,
        snoozed_until=decision.snoozed_until,
        created_at=decision.created_at,
    )


def _decision_to_read_from_db(session: Session, decision: Decision) -> DecisionRead:
    instrument = session.get(Instrument, decision.instrument_id)
    instrument_name = instrument.name if instrument else "?"
    rows = session.exec(
        select(DecisionEvidence).where(DecisionEvidence.decision_id == decision.id)
    ).all()

    def _items(kind: EvidenceKind) -> list[EvidenceItemSchema]:
        return [
            EvidenceItemSchema(code=r.code, params=json.loads(r.params_json))
            for r in rows
            if r.kind == kind
        ]

    return DecisionRead(
        id=decision.id,  # type: ignore[arg-type]
        portfolio_id=decision.portfolio_id,
        position_id=decision.position_id,
        instrument_id=decision.instrument_id,
        instrument_name=instrument_name,
        action=decision.action.value,
        current_weight_pct=decision.current_weight_pct,
        target_weight_pct=decision.target_weight_pct,
        indicative_amount=decision.indicative_amount,
        indicative_amount_currency=decision.indicative_amount_currency,
        indicative_amount_not_computable_reason=decision.indicative_amount_not_computable_reason,
        entry_price_low=decision.entry_price_low,
        entry_price_high=decision.entry_price_high,
        horizon=decision.horizon,
        review_date=decision.review_date,
        confidence=DecisionConfidenceSchema(
            overall=decision.confidence_overall,
            data_quality=decision.confidence_data_quality,
            model_agreement=decision.confidence_model_agreement,
            portfolio_fit=decision.confidence_portfolio_fit,
        ),
        combined_score=decision.combined_score,
        freshness=decision.freshness,
        is_demo=decision.is_demo,
        model_version=decision.model_version,
        supporting_evidence=_items(EvidenceKind.SUPPORTING),
        contrary_evidence=_items(EvidenceKind.CONTRARY),
        major_risks=_items(EvidenceKind.RISK),
        invalidation_conditions=_items(EvidenceKind.INVALIDATION),
        assumptions=_items(EvidenceKind.ASSUMPTION),
        dismissed=decision.dismissed,
        snoozed_until=decision.snoozed_until,
        created_at=decision.created_at,
    )


def list_decisions(session: Session, portfolio_id: int) -> list[DecisionRead]:
    """Latest non-dismissed, non-snoozed decision per position (each "Analyze" run
    appends fresh rows; older ones for the same position are superseded, not deleted).
    """
    rows = list(
        session.exec(
            select(Decision)
            .where(Decision.portfolio_id == portfolio_id, Decision.dismissed == False)  # noqa: E712
            .order_by(Decision.created_at.desc())  # type: ignore[attr-defined]
        ).all()
    )
    today = datetime.now(UTC).date()
    latest_by_position: dict[int, Decision] = {}
    for row in rows:
        if row.snoozed_until is not None and row.snoozed_until > today:
            continue
        if row.position_id not in latest_by_position:
            latest_by_position[row.position_id] = row
    return [
        _decision_to_read_from_db(session, d)
        for d in sorted(latest_by_position.values(), key=lambda d: d.created_at, reverse=True)
    ]


def get_decision(session: Session, decision_id: int) -> DecisionRead:
    decision = session.get(Decision, decision_id)
    if decision is None:
        raise DomainError("decision_not_found", f"Decision {decision_id} not found.")
    return _decision_to_read_from_db(session, decision)


def dismiss_decision(session: Session, decision_id: int) -> DecisionRead:
    decision = session.get(Decision, decision_id)
    if decision is None:
        raise DomainError("decision_not_found", f"Decision {decision_id} not found.")
    decision.dismissed = True
    decision.dismissed_at = datetime.now(UTC)
    session.add(decision)
    session.commit()
    session.refresh(decision)
    return _decision_to_read_from_db(session, decision)


def snooze_decision(session: Session, decision_id: int, until: str) -> DecisionRead:
    from datetime import date as date_cls

    decision = session.get(Decision, decision_id)
    if decision is None:
        raise DomainError("decision_not_found", f"Decision {decision_id} not found.")
    decision.snoozed_until = date_cls.fromisoformat(until)
    session.add(decision)
    session.commit()
    session.refresh(decision)
    return _decision_to_read_from_db(session, decision)
