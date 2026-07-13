"""Persisted decision-engine output (CLAUDE.md Phase 4 §11). Append-only, like
`Transaction`: each "Analyze my portfolio" run inserts fresh rows rather than mutating
old ones, so `inputs_snapshot_json` always reflects exactly what informed that specific
call — a prerequisite for a future journal/performance-tracking phase (CLAUDE.md §9).
Dismiss/snooze are stored fields, not deletes.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel

from meridian_backend.domain.models.core import utcnow


class DecisionAction(StrEnum):
    BUY = "buy"
    BUY_GRADUALLY = "buy_gradually"
    HOLD = "hold"
    REDUCE = "reduce"
    SELL = "sell"
    AVOID = "avoid"
    WAIT = "wait"


class EvidenceKind(StrEnum):
    SUPPORTING = "supporting"
    CONTRARY = "contrary"
    RISK = "risk"
    ASSUMPTION = "assumption"
    INVALIDATION = "invalidation"


class Decision(SQLModel, table=True):
    __tablename__ = "decision"

    id: int | None = Field(default=None, primary_key=True)
    portfolio_id: int = Field(foreign_key="portfolio.id", index=True)
    position_id: int = Field(foreign_key="position.id", index=True)
    instrument_id: int = Field(foreign_key="instrument.id", index=True)

    action: DecisionAction
    current_weight_pct: float | None = None
    target_weight_pct: float | None = None
    indicative_amount: float | None = None
    indicative_amount_currency: str | None = None
    indicative_amount_not_computable_reason: str | None = None
    entry_price_low: float | None = None
    entry_price_high: float | None = None
    horizon: str
    review_date: date

    confidence_overall: float
    confidence_data_quality: float
    confidence_model_agreement: float
    confidence_portfolio_fit: float
    combined_score: float

    freshness: str
    is_demo: bool = Field(default=False)
    model_version: str

    inputs_snapshot_json: str
    """JSON blob: the bars window, provenance, and profile fields actually used —
    lets a future journal/performance-tracking phase replay exactly what informed this
    call, per CLAUDE.md §9."""

    dismissed: bool = Field(default=False)
    dismissed_at: datetime | None = None
    snoozed_until: date | None = None

    created_at: datetime = Field(default_factory=utcnow, index=True)


class DecisionEvidence(SQLModel, table=True):
    __tablename__ = "decision_evidence"

    id: int | None = Field(default=None, primary_key=True)
    decision_id: int = Field(foreign_key="decision.id", index=True)
    kind: EvidenceKind
    code: str
    params_json: str = Field(default="{}")
