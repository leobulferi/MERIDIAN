"""Unit tests for the five pure decision model modules and the ensemble (CLAUDE.md
Phase 4 §8-§10): known-value/property checks and the hard safeguard invariants —
confidence never rises when data quality falls, stale/DEMO data forbids new-money
actions, concentration breaches force AVOID.
"""

from __future__ import annotations

import pytest

from meridian_backend.decisions import ensemble, models
from meridian_backend.decisions.types import DecisionResult
from meridian_backend.quant.types import NotComputable

RISING_CLOSES = [100.0 + i * 0.5 for i in range(260)]  # steady uptrend, 260 daily bars
FLAT_CLOSES = [100.0] * 260


def _combine(**overrides: object) -> DecisionResult:
    trend = models.trend_model(RISING_CLOSES)
    momentum = models.momentum_model(RISING_CLOSES)
    volatility = models.volatility_state_model(RISING_CLOSES)
    portfolio_fit = models.portfolio_fit_model(5.0, 20.0)
    data_confidence = models.data_confidence_model("eod", 0.9, "api")
    defaults: dict[str, object] = dict(
        trend=trend,
        momentum=momentum,
        volatility=volatility,
        portfolio_fit=portfolio_fit,
        data_confidence=data_confidence,
        current_weight_pct=5.0,
        current_price=RISING_CLOSES[-1],
        atr=2.0,
        is_demo_or_stale=False,
        history_window_days=len(RISING_CLOSES),
        available_budget=200.0,
        available_budget_currency="USD",
        max_position_fraction_pct=20.0,
        portfolio_total_value=10000.0,
    )
    defaults.update(overrides)
    return ensemble.combine(**defaults)  # type: ignore[arg-type]


# --- model modules: known values / NotComputable ---


def test_trend_model_bullish_on_steady_uptrend() -> None:
    result = models.trend_model(RISING_CLOSES)
    assert not isinstance(result, NotComputable)
    assert result.direction == "bullish"
    assert result.score == pytest.approx(1.0)


def test_trend_model_not_computable_below_minimum_bars() -> None:
    result = models.trend_model(RISING_CLOSES[:30])
    assert isinstance(result, NotComputable)


def test_trend_model_neutral_on_flat_prices() -> None:
    result = models.trend_model(FLAT_CLOSES)
    assert not isinstance(result, NotComputable)
    assert result.direction == "neutral"
    assert result.score == 0.0


def test_momentum_model_bullish_on_steady_uptrend() -> None:
    result = models.momentum_model(RISING_CLOSES)
    assert not isinstance(result, NotComputable)
    assert result.direction == "bullish"
    assert result.score > 0


def test_momentum_model_not_computable_below_minimum_bars() -> None:
    result = models.momentum_model(RISING_CLOSES[:100])
    assert isinstance(result, NotComputable)


def test_volatility_state_model_normal_when_stable() -> None:
    result = models.volatility_state_model(RISING_CLOSES)
    assert not isinstance(result, NotComputable)
    assert result.direction == "neutral"  # volatility never claims a price direction


def test_volatility_state_model_elevated_when_recent_swings_spike() -> None:
    volatile_tail = list(FLAT_CLOSES[:-21])
    for i in range(21):
        volatile_tail.append(100.0 * (1.1 if i % 2 == 0 else 0.9))
    result = models.volatility_state_model(volatile_tail)
    assert not isinstance(result, NotComputable)
    assert result.score < 0  # elevated vol is a caution signal


def test_portfolio_fit_model_concentration_breach() -> None:
    result = models.portfolio_fit_model(25.0, 20.0)
    assert not isinstance(result, NotComputable)
    assert result.score == pytest.approx(-1.0)


def test_portfolio_fit_model_diversifying_when_well_under_cap() -> None:
    result = models.portfolio_fit_model(2.0, 20.0)
    assert not isinstance(result, NotComputable)
    assert result.score > 0


def test_portfolio_fit_model_not_computable_without_weight() -> None:
    assert isinstance(models.portfolio_fit_model(None, 20.0), NotComputable)


def test_data_confidence_model_caps_confidence_for_demo() -> None:
    demo = models.data_confidence_model("demo", 0.95, "fixture")
    real = models.data_confidence_model("eod", 0.95, "api")
    assert demo.confidence < real.confidence
    assert demo.confidence <= 0.5


# --- ensemble: action mapping and hard safeguards ---


def test_ensemble_strong_bullish_signals_produce_buy() -> None:
    result = _combine()
    assert result.action == "BUY"
    assert result.indicative_amount is not None
    assert result.indicative_amount > 0


def test_ensemble_concentration_breach_forces_avoid_even_when_bullish() -> None:
    breach_fit = models.portfolio_fit_model(25.0, 20.0)
    result = _combine(portfolio_fit=breach_fit, current_weight_pct=25.0)
    assert result.action == "AVOID"


def test_ensemble_demo_data_never_recommends_new_money() -> None:
    result = _combine(is_demo_or_stale=True)
    assert result.action not in ("BUY", "BUY_GRADUALLY")
    assert result.confidence.overall <= ensemble.STALE_CONFIDENCE_CAP


def test_ensemble_low_confidence_forces_wait() -> None:
    low_confidence = models.data_confidence_model("demo", 0.05, "fixture")
    result = _combine(data_confidence=low_confidence, is_demo_or_stale=True)
    assert result.action == "WAIT"
    assert result.confidence.overall < ensemble.CONFIDENCE_FLOOR


def test_ensemble_missing_models_are_excluded_and_recorded() -> None:
    result = _combine(trend=NotComputable(reason="need_at_least_60_daily_bars"))
    assert "trend" in result.missing_models


def test_ensemble_is_deterministic_same_inputs_same_output() -> None:
    r1 = _combine()
    r2 = _combine()
    assert r1.action == r2.action
    assert r1.combined_score == pytest.approx(r2.combined_score)
    assert r1.confidence.overall == pytest.approx(r2.confidence.overall)


def test_ensemble_confidence_never_rises_when_data_quality_falls() -> None:
    """Hard invariant (CLAUDE.md §1/§10): holding model agreement and portfolio fit
    fixed, decreasing data quality must never increase overall confidence.
    """
    high_quality = models.data_confidence_model("eod", 0.95, "api")
    low_quality = models.data_confidence_model("eod", 0.3, "api")
    assert low_quality.confidence < high_quality.confidence

    result_high = _combine(data_confidence=high_quality)
    result_low = _combine(data_confidence=low_quality)
    assert result_low.confidence.overall <= result_high.confidence.overall


def test_ensemble_no_computable_models_results_in_wait() -> None:
    result = _combine(
        trend=NotComputable(reason="x"),
        momentum=NotComputable(reason="x"),
        volatility=NotComputable(reason="x"),
        portfolio_fit=NotComputable(reason="x"),
    )
    assert result.action == "WAIT"
