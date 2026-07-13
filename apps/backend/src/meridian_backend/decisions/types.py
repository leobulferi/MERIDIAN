"""Shared shapes for the decision engine's model modules and ensemble (CLAUDE.md Phase 4
§8/§9). Pure dataclasses — no I/O, no DB. `EvidenceItem.code` is an i18n key suffix
translated client-side (the same pattern already used for `ProfileInconsistency`), never
server-rendered prose, so results are language-agnostic here.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

Direction = Literal["bullish", "bearish", "neutral"]
Action = Literal["BUY", "BUY_GRADUALLY", "HOLD", "REDUCE", "SELL", "AVOID", "WAIT"]
EvidenceParams = Mapping[str, float | str | int]


@dataclass(frozen=True)
class EvidenceItem:
    code: str
    params: EvidenceParams = field(default_factory=dict)


@dataclass(frozen=True)
class ModelResult:
    """`horizon` here is internal/diagnostic only (never serialized to the API) — the
    user-facing horizon is `DecisionResult.horizon`, a *code* translated client-side.
    """

    name: str
    score: float  # -1..1
    direction: Direction
    confidence: float  # 0..1
    evidence: list[EvidenceItem]
    risks: list[EvidenceItem]
    data_requirements: list[str]
    missing_data: list[str]
    horizon: str
    model_version: str


@dataclass(frozen=True)
class ConfidenceBreakdown:
    overall: float
    data_quality: float
    model_agreement: float
    portfolio_fit: float


@dataclass(frozen=True)
class DecisionResult:
    action: Action
    current_weight_pct: float | None
    target_weight_pct: float | None
    indicative_amount: float | None
    indicative_amount_currency: str | None
    indicative_amount_not_computable_reason: str | None
    entry_price_low: float | None
    entry_price_high: float | None
    horizon: str
    """A code (e.g. "six_to_twelve_months"), translated client-side via
    `decisions.horizon_<code>` — never raw English prose, so the UI stays bilingual."""
    review_after_days: int
    confidence: ConfidenceBreakdown
    supporting_evidence: list[EvidenceItem]
    contrary_evidence: list[EvidenceItem]
    major_risks: list[EvidenceItem]
    invalidation_conditions: list[EvidenceItem]
    assumptions: list[EvidenceItem]
    combined_score: float
    missing_models: list[str]
    is_demo_or_stale: bool
    model_version: str
