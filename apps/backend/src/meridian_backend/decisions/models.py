"""The five model modules (CLAUDE.md Phase 4 §8) — deliberately simple and transparent,
not the full 21-family spec. Each is a pure function over already-fetched data (closes,
weights, provenance) and returns a `ModelResult`, or `NotComputable` if its own minimum
sample size isn't met. `trend`/`momentum`/`volatility` consume ascending-date daily
close prices; `portfolio_fit` consumes a position's current weight; `data_confidence`
consumes provenance fields and never fails.
"""

from __future__ import annotations

from collections.abc import Sequence

from meridian_backend.decisions.types import Direction, EvidenceItem, ModelResult
from meridian_backend.quant import returns as quant_returns
from meridian_backend.quant import risk as quant_risk
from meridian_backend.quant.indicators import realized_volatility, sma
from meridian_backend.quant.returns import simple_returns
from meridian_backend.quant.types import NotComputable

# --- (a) trend ---

TREND_MIN_BARS = 60
TREND_SHORT_WINDOW = 50
TREND_FULL_LONG_WINDOW = 200
TREND_MODEL_VERSION = "trend-v1"


def trend_model(closes: Sequence[float]) -> ModelResult | NotComputable:
    n = len(closes)
    if n < TREND_MIN_BARS:
        return NotComputable(
            reason=f"need_at_least_{TREND_MIN_BARS}_daily_bars", missing=["price_history"]
        )
    reduced_confidence = n < TREND_FULL_LONG_WINDOW + 1
    short_window = min(TREND_SHORT_WINDOW, n // 2)
    long_window = min(TREND_FULL_LONG_WINDOW, n - 1)
    if long_window <= short_window:
        long_window = n - 1
        short_window = max(5, long_window // 4)

    sma_short = sma(closes, short_window)
    sma_long = sma(closes, long_window)
    if isinstance(sma_short, NotComputable) or isinstance(sma_long, NotComputable):
        return NotComputable(reason="sma_not_computable", missing=["price_history"])

    price = closes[-1]
    s, long_avg = sma_short[-1], sma_long[-1]
    params = {"price": round(price, 4), "sma_short": round(s, 4), "sma_long": round(long_avg, 4)}

    score: float
    direction: Direction
    if price > s > long_avg:
        score, direction = 1.0, "bullish"
        evidence = [EvidenceItem("trend_bullish_above_smas", params)]
        risks: list[EvidenceItem] = []
    elif price < s < long_avg:
        score, direction = -1.0, "bearish"
        evidence = [EvidenceItem("trend_bearish_below_smas", params)]
        risks = []
    else:
        score, direction = 0.0, "neutral"
        evidence = [EvidenceItem("trend_mixed_signals", params)]
        risks = [EvidenceItem("trend_unclear", {})]

    confidence = 0.5 if reduced_confidence else 0.85
    missing = ["full_200_day_history"] if reduced_confidence else []
    return ModelResult(
        name="trend",
        score=score,
        direction=direction,
        confidence=confidence,
        evidence=evidence,
        risks=risks,
        data_requirements=["daily_close_price_history"],
        missing_data=missing,
        horizon="6-12 months",
        model_version=TREND_MODEL_VERSION,
    )


# --- (b) momentum ---

MOMENTUM_MIN_BARS = 126  # ~6 trading months
MOMENTUM_FULL_WINDOW = 252  # ~12 trading months
MOMENTUM_SCORE_SCALE = 2.0  # a risk-adjusted return (Sharpe-like) of +-2 maps to +-1
MOMENTUM_MODEL_VERSION = "momentum-v1"


def momentum_model(closes: Sequence[float]) -> ModelResult | NotComputable:
    n = len(closes)
    if n - 1 < MOMENTUM_MIN_BARS:
        return NotComputable(
            reason=f"need_at_least_{MOMENTUM_MIN_BARS + 1}_daily_bars", missing=["price_history"]
        )
    window = min(MOMENTUM_FULL_WINDOW, n - 1)
    windowed_closes = closes[-(window + 1) :]
    period_returns = simple_returns(windowed_closes)
    if isinstance(period_returns, NotComputable):
        return period_returns

    risk_adjusted = quant_risk.sharpe_ratio(period_returns, risk_free_rate=0.0)
    cumulative = quant_returns.cumulative_return(windowed_closes)
    if isinstance(risk_adjusted, NotComputable) or isinstance(cumulative, NotComputable):
        return NotComputable(reason="risk_adjusted_return_not_computable", missing=[])

    score = max(-1.0, min(1.0, risk_adjusted / MOMENTUM_SCORE_SCALE))
    params = {
        "cumulative_return_pct": round(cumulative * 100, 2),
        "risk_adjusted_return": round(risk_adjusted, 3),
        "window_days": window,
    }
    direction: Direction
    risks: list[EvidenceItem]
    if score > 0.15:
        direction = "bullish"
        evidence = [EvidenceItem("momentum_positive_risk_adjusted", params)]
        risks = []
    elif score < -0.15:
        direction = "bearish"
        evidence = [EvidenceItem("momentum_negative_risk_adjusted", params)]
        risks = []
    else:
        direction = "neutral"
        evidence = [EvidenceItem("momentum_flat", params)]
        risks = []

    reduced_confidence = window < MOMENTUM_FULL_WINDOW
    confidence = 0.55 if reduced_confidence else 0.8
    missing = ["full_252_day_history"] if reduced_confidence else []
    return ModelResult(
        name="momentum",
        score=score,
        direction=direction,
        confidence=confidence,
        evidence=evidence,
        risks=risks,
        data_requirements=["daily_close_price_history"],
        missing_data=missing,
        horizon="6-12 months",
        model_version=MOMENTUM_MODEL_VERSION,
    )


# --- (c) volatility state ---

VOLATILITY_MIN_BARS = 60
VOLATILITY_SHORT_WINDOW = 21  # ~1 trading month
VOLATILITY_ELEVATED_RATIO = 1.5
VOLATILITY_LOW_RATIO = 0.7
VOLATILITY_MODEL_VERSION = "volatility-v1"


def volatility_state_model(closes: Sequence[float]) -> ModelResult | NotComputable:
    n = len(closes)
    if n < VOLATILITY_MIN_BARS:
        return NotComputable(
            reason=f"need_at_least_{VOLATILITY_MIN_BARS}_daily_bars", missing=["price_history"]
        )
    all_returns = simple_returns(closes)
    if isinstance(all_returns, NotComputable):
        return all_returns
    short_returns = all_returns[-VOLATILITY_SHORT_WINDOW:]
    long_vol = realized_volatility(all_returns)
    short_vol = realized_volatility(short_returns)
    if isinstance(long_vol, NotComputable) or isinstance(short_vol, NotComputable) or long_vol == 0:
        return NotComputable(reason="volatility_not_computable", missing=[])

    ratio = short_vol / long_vol
    params = {
        "short_volatility_pct": round(short_vol * 100, 2),
        "long_volatility_pct": round(long_vol * 100, 2),
        "ratio": round(ratio, 2),
    }
    # Elevated volatility is a caution signal, not a view on price direction — `direction`
    # stays "neutral" even though `score` goes negative to pull the ensemble toward
    # conservatism (CLAUDE.md Phase 4 plan: "not a view on direction").
    if ratio >= VOLATILITY_ELEVATED_RATIO:
        score = -0.6
        evidence = [EvidenceItem("volatility_elevated", params)]
        risks = [EvidenceItem("volatility_elevated_risk", params)]
    elif ratio <= VOLATILITY_LOW_RATIO:
        score = 0.2
        evidence = [EvidenceItem("volatility_low", params)]
        risks = []
    else:
        score = 0.0
        evidence = [EvidenceItem("volatility_normal", params)]
        risks = []

    return ModelResult(
        name="volatility",
        score=score,
        direction="neutral",
        confidence=0.75,
        evidence=evidence,
        risks=risks,
        data_requirements=["daily_close_price_history"],
        missing_data=[],
        horizon="1-3 months",
        model_version=VOLATILITY_MODEL_VERSION,
    )


# --- (d) portfolio fit ---

PORTFOLIO_FIT_MODEL_VERSION = "portfolio-fit-v1"


def portfolio_fit_model(
    current_weight_pct: float | None, weight_cap_pct: float
) -> ModelResult | NotComputable:
    if current_weight_pct is None:
        return NotComputable(reason="position_weight_not_computable", missing=["portfolio_weight"])

    params = {"current_weight_pct": round(current_weight_pct, 2), "weight_cap_pct": weight_cap_pct}
    approaching_threshold = weight_cap_pct * 0.75

    if current_weight_pct >= weight_cap_pct:
        score = -1.0
        evidence = [EvidenceItem("portfolio_fit_concentration_breach", params)]
        risks = [EvidenceItem("single_position_concentration", params)]
    elif current_weight_pct >= approaching_threshold:
        score = -0.4
        evidence = [EvidenceItem("portfolio_fit_approaching_cap", params)]
        risks = [EvidenceItem("single_position_concentration", params)]
    else:
        score = 0.3
        evidence = [EvidenceItem("portfolio_fit_diversifying", params)]
        risks = []

    return ModelResult(
        name="portfolio_fit",
        score=score,
        direction="neutral",
        confidence=1.0,
        evidence=evidence,
        risks=risks,
        data_requirements=["current_portfolio_weights"],
        missing_data=[],
        horizon="immediate",
        model_version=PORTFOLIO_FIT_MODEL_VERSION,
    )


# --- (e) data confidence ---

DATA_CONFIDENCE_MODEL_VERSION = "data-confidence-v1"
_STALE_OR_DEMO_CAP = 0.5
_CACHED_CAP = 0.7


def data_confidence_model(freshness: str, quality_score: float, source_type: str) -> ModelResult:
    confidence = max(0.0, min(1.0, quality_score))
    if freshness in ("demo", "simulated"):
        confidence = min(confidence, _STALE_OR_DEMO_CAP)
        code = "data_quality_demo_watermark"
    elif freshness == "cached" or source_type == "cache":
        confidence = min(confidence, _CACHED_CAP)
        code = "data_quality_degraded_cache"
    elif confidence >= 0.8:
        code = "data_quality_high"
    else:
        code = "data_quality_degraded_cache"

    params: dict[str, float | str | int] = {
        "freshness": freshness,
        "quality_score": round(quality_score, 3),
    }
    return ModelResult(
        name="data_confidence",
        score=0.0,
        direction="neutral",
        confidence=confidence,
        evidence=[EvidenceItem(code, params)],
        risks=[EvidenceItem("stale_data_source", params)]
        if freshness in ("demo", "simulated", "cached")
        else [],
        data_requirements=["market_data_provenance"],
        missing_data=[],
        horizon="n/a",
        model_version=DATA_CONFIDENCE_MODEL_VERSION,
    )
