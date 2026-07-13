"""Decision engine output schemas (CLAUDE.md Phase 4 §9/§11/§12). `EvidenceItemSchema`
carries an i18n key (`code`) plus interpolation params, translated client-side — the same
pattern `ProfileInconsistency` already established, so evidence/risk/assumption/
invalidation text is generated once in the UI layer for both IT and EN, never twice
server-side.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class EvidenceItemSchema(BaseModel):
    code: str
    params: dict[str, float | str | int] = {}


class DecisionConfidenceSchema(BaseModel):
    overall: float
    data_quality: float
    model_agreement: float
    portfolio_fit: float


class DecisionRead(BaseModel):
    id: int
    portfolio_id: int
    position_id: int
    instrument_id: int
    instrument_name: str
    action: str
    current_weight_pct: float | None
    target_weight_pct: float | None
    indicative_amount: float | None
    indicative_amount_currency: str | None
    indicative_amount_not_computable_reason: str | None
    entry_price_low: float | None
    entry_price_high: float | None
    horizon: str
    review_date: date
    confidence: DecisionConfidenceSchema
    combined_score: float
    freshness: str
    is_demo: bool
    model_version: str
    supporting_evidence: list[EvidenceItemSchema]
    contrary_evidence: list[EvidenceItemSchema]
    major_risks: list[EvidenceItemSchema]
    invalidation_conditions: list[EvidenceItemSchema]
    assumptions: list[EvidenceItemSchema]
    dismissed: bool
    snoozed_until: date | None
    created_at: datetime


class UnsupportedInstrument(BaseModel):
    instrument_id: int
    instrument_name: str
    reason: str


class GenerateDecisionsResponse(BaseModel):
    decisions: list[DecisionRead]
    unsupported: list[UnsupportedInstrument]
    generated_at: datetime
