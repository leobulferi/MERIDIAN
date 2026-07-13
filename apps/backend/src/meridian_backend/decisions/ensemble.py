"""Rule-based ensemble (CLAUDE.md Phase 4 §9/§10) — documented fixed weights, no
ML/adaptation. Combines the four directional model modules into one score, decomposes
confidence so it can never rise when data quality falls, maps the score to an action via
documented thresholds, and applies the two hard overrides (concentration breach ->
AVOID, low confidence -> WAIT) plus the stale/DEMO-data conservatism cap.
"""

from __future__ import annotations

from meridian_backend.decisions.types import (
    Action,
    ConfidenceBreakdown,
    DecisionResult,
    EvidenceItem,
    ModelResult,
)
from meridian_backend.quant.types import NotComputable

MODEL_WEIGHTS: dict[str, float] = {
    "trend": 0.30,
    "momentum": 0.30,
    "volatility": 0.15,
    "portfolio_fit": 0.25,
}

CONFIDENCE_FLOOR = 0.25
HARD_CONCENTRATION_BREACH_SCORE = -0.8
STALE_CONFIDENCE_CAP = 0.5
CONSERVATIVE_ACTIONS: frozenset[Action] = frozenset({"HOLD", "WAIT", "REDUCE", "SELL", "AVOID"})
ENSEMBLE_MODEL_VERSION = "ensemble-v1"

_BUY_THRESHOLD = 0.5
_BUY_GRADUALLY_THRESHOLD = 0.15
_REDUCE_THRESHOLD = -0.15
_SELL_THRESHOLD = -0.5

BUY_ONE_OFF_CONTRIBUTION_MULTIPLE = 3.0


def _action_from_score(score: float) -> Action:
    if score >= _BUY_THRESHOLD:
        return "BUY"
    if score >= _BUY_GRADUALLY_THRESHOLD:
        return "BUY_GRADUALLY"
    if score > _REDUCE_THRESHOLD:
        return "HOLD"
    if score > _SELL_THRESHOLD:
        return "REDUCE"
    return "SELL"


def _horizon_and_review(action: Action) -> tuple[str, int]:
    """Returns a horizon *code* (translated client-side via `decisions.horizon_<code>`,
    the same i18n pattern as evidence codes) — never raw English prose, so the UI stays
    bilingual (CLAUDE.md §8).
    """
    if action in ("BUY", "BUY_GRADUALLY", "HOLD"):
        return "six_to_twelve_months", 90
    if action in ("REDUCE", "SELL"):
        return "immediate_to_one_month", 14
    return "revisit_in_one_month", 30


def _invalidation_conditions(action: Action) -> list[EvidenceItem]:
    if action in ("BUY", "BUY_GRADUALLY", "HOLD"):
        return [
            EvidenceItem("invalidation_price_closes_below_sma_long"),
            EvidenceItem("invalidation_momentum_turns_negative"),
        ]
    if action in ("REDUCE", "SELL", "AVOID"):
        return [
            EvidenceItem("invalidation_price_recovers_above_sma_long"),
            EvidenceItem("invalidation_volatility_normalizes"),
        ]
    return [EvidenceItem("invalidation_data_confidence_improves")]


def combine(
    *,
    trend: ModelResult | NotComputable,
    momentum: ModelResult | NotComputable,
    volatility: ModelResult | NotComputable,
    portfolio_fit: ModelResult | NotComputable,
    data_confidence: ModelResult,
    current_weight_pct: float | None,
    current_price: float | None,
    atr: float | None,
    is_demo_or_stale: bool,
    history_window_days: int,
    available_budget: float | None,
    available_budget_currency: str | None,
    max_position_fraction_pct: float,
    portfolio_total_value: float | None,
) -> DecisionResult:
    directional = {
        "trend": trend,
        "momentum": momentum,
        "volatility": volatility,
        "portfolio_fit": portfolio_fit,
    }
    computable = {n: m for n, m in directional.items() if not isinstance(m, NotComputable)}
    missing_models = [n for n, m in directional.items() if isinstance(m, NotComputable)]

    supporting: list[EvidenceItem] = []
    contrary: list[EvidenceItem] = []
    major_risks: list[EvidenceItem] = []
    assumptions: list[EvidenceItem] = [
        EvidenceItem("assumption_sizing_fixed_percentage_rule"),
        EvidenceItem("assumption_history_window_days", {"days": history_window_days}),
    ]
    if missing_models:
        assumptions.append(
            EvidenceItem("assumption_models_excluded", {"models": ",".join(missing_models)})
        )

    if not computable:
        combined_score = 0.0
    else:
        weight_sum = sum(MODEL_WEIGHTS[n] for n in computable)
        combined_score = (
            sum(MODEL_WEIGHTS[n] * computable[n].score for n in computable) / weight_sum
        )

    matches = 0
    for model in computable.values():
        same_sign = (
            (model.score > 0 and combined_score > 0)
            or (model.score < 0 and combined_score < 0)
            or (abs(model.score) < 1e-9)
        )
        if same_sign:
            matches += 1
            supporting.extend(model.evidence)
        else:
            contrary.extend(model.evidence)
        major_risks.extend(model.risks)
    model_agreement = (matches / len(computable)) if computable else 0.0

    action = _action_from_score(combined_score) if computable else "WAIT"
    if not computable:
        assumptions.append(EvidenceItem("assumption_no_models_computable"))

    portfolio_fit_confidence = (
        portfolio_fit.confidence if not isinstance(portfolio_fit, NotComputable) else 0.5
    )
    overall_confidence = round(
        data_confidence.confidence * (0.4 + 0.3 * model_agreement + 0.3 * portfolio_fit_confidence),
        3,
    )
    overall_confidence = max(0.0, min(1.0, overall_confidence))

    # --- hard override 1: concentration breach forces AVOID ---
    if (
        not isinstance(portfolio_fit, NotComputable)
        and portfolio_fit.score <= HARD_CONCENTRATION_BREACH_SCORE
        and action in ("BUY", "BUY_GRADUALLY")
    ):
        action = "AVOID"
        assumptions.append(EvidenceItem("limitation_portfolio_concentration_breach"))

    # --- hard override 2: stale/DEMO data caps confidence and forbids new-money actions ---
    if is_demo_or_stale:
        overall_confidence = min(overall_confidence, STALE_CONFIDENCE_CAP)
        if action not in CONSERVATIVE_ACTIONS:
            action = "HOLD"
            assumptions.append(EvidenceItem("limitation_demo_or_stale_no_new_money_action"))

    # --- hard override 3: confidence floor forces WAIT ---
    if overall_confidence < CONFIDENCE_FLOOR:
        action = "WAIT"
        assumptions.append(EvidenceItem("limitation_insufficient_data_confidence"))

    horizon, review_after_days = _horizon_and_review(action)
    invalidation_conditions = _invalidation_conditions(action)

    entry_low = entry_high = None
    if current_price is not None and atr is not None:
        entry_low = current_price - 0.5 * atr
        entry_high = current_price + 0.5 * atr

    target_weight_pct: float | None = None
    if current_weight_pct is not None:
        if action == "BUY":
            target_weight_pct = min(max_position_fraction_pct, current_weight_pct + 5.0)
        elif action == "BUY_GRADUALLY":
            target_weight_pct = min(max_position_fraction_pct, current_weight_pct + 2.0)
        elif action in ("REDUCE",):
            target_weight_pct = max(0.0, current_weight_pct - 5.0)
        elif action == "SELL":
            target_weight_pct = 0.0
        else:
            target_weight_pct = current_weight_pct

    indicative_amount: float | None = None
    indicative_amount_reason: str | None = None
    if action in ("BUY", "BUY_GRADUALLY"):
        if available_budget is None:
            indicative_amount_reason = "no_profile_contribution_data"
        elif portfolio_total_value is None or current_weight_pct is None:
            indicative_amount_reason = "portfolio_value_not_computable"
        else:
            budget = (
                available_budget
                if action == "BUY_GRADUALLY"
                else available_budget * BUY_ONE_OFF_CONTRIBUTION_MULTIPLE
            )
            max_position_value = max_position_fraction_pct / 100 * portfolio_total_value
            current_position_value = current_weight_pct / 100 * portfolio_total_value
            room_left = max(0.0, max_position_value - current_position_value)
            indicative_amount = round(min(budget, room_left), 2)
    else:
        indicative_amount_reason = "not_applicable_for_this_action"

    return DecisionResult(
        action=action,
        current_weight_pct=current_weight_pct,
        target_weight_pct=target_weight_pct,
        indicative_amount=indicative_amount,
        indicative_amount_currency=available_budget_currency
        if indicative_amount is not None
        else None,
        indicative_amount_not_computable_reason=indicative_amount_reason,
        entry_price_low=entry_low,
        entry_price_high=entry_high,
        horizon=horizon,
        review_after_days=review_after_days,
        confidence=ConfidenceBreakdown(
            overall=overall_confidence,
            data_quality=data_confidence.confidence,
            model_agreement=model_agreement,
            portfolio_fit=portfolio_fit_confidence,
        ),
        supporting_evidence=supporting,
        contrary_evidence=contrary,
        major_risks=major_risks,
        invalidation_conditions=invalidation_conditions,
        assumptions=assumptions,
        combined_score=combined_score,
        missing_models=missing_models,
        is_demo_or_stale=is_demo_or_stale,
        model_version=ENSEMBLE_MODEL_VERSION,
    )
