"""Daily-data technical indicators and volatility/drawdown measures. Every `*_series`
function returns only the indices where the value is actually defined (no NaN-padding at
the front) — the caller's series is shorter than the input by construction, and the
"latest" reading is simply `series[-1]`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from meridian_backend.quant.types import NotComputable

MIN_RSI_WINDOW = 1


def _clean(values: Sequence[float]) -> np.ndarray | None:
    arr = np.asarray(values, dtype=float)
    if arr.size == 0 or np.any(np.isnan(arr)):
        return None
    return arr


def sma(prices: Sequence[float], window: int) -> list[float] | NotComputable:
    if window < 1:
        return NotComputable(reason="window_must_be_positive", missing=[])
    arr = _clean(prices)
    if arr is None or len(arr) < window:
        return NotComputable(reason=f"need_at_least_{window}_prices", missing=["prices"])
    kernel = np.ones(window) / window
    valid = np.convolve(arr, kernel, mode="valid")
    return list(valid)


def ema(prices: Sequence[float], window: int) -> list[float] | NotComputable:
    if window < 1:
        return NotComputable(reason="window_must_be_positive", missing=[])
    arr = _clean(prices)
    if arr is None or len(arr) < window:
        return NotComputable(reason=f"need_at_least_{window}_prices", missing=["prices"])
    alpha = 2.0 / (window + 1)
    seed = float(np.mean(arr[:window]))
    out = [seed]
    for price in arr[window:]:
        out.append(out[-1] + alpha * (float(price) - out[-1]))
    return out


def momentum(prices: Sequence[float], window: int) -> list[float] | NotComputable:
    """Rate of change: `p[t] / p[t-window] - 1`."""
    if window < 1:
        return NotComputable(reason="window_must_be_positive", missing=[])
    arr = _clean(prices)
    if arr is None or len(arr) <= window:
        return NotComputable(reason=f"need_more_than_{window}_prices", missing=["prices"])
    return list(arr[window:] / arr[:-window] - 1.0)


def rsi(prices: Sequence[float], window: int = 14) -> list[float] | NotComputable:
    """Wilder's RSI: Wilder-smoothed average gain / average loss over `window` periods."""
    arr = _clean(prices)
    if arr is None or len(arr) < window + 1:
        return NotComputable(reason=f"need_at_least_{window + 1}_prices", missing=["prices"])
    deltas = np.diff(arr)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)

    avg_gain = float(np.mean(gains[:window]))
    avg_loss = float(np.mean(losses[:window]))
    out = []

    def _rsi_value(gain: float, loss: float) -> float:
        if loss == 0:
            return 100.0
        rs = gain / loss
        return 100.0 - (100.0 / (1.0 + rs))

    out.append(_rsi_value(avg_gain, avg_loss))
    for i in range(window, len(gains)):
        avg_gain = (avg_gain * (window - 1) + gains[i]) / window
        avg_loss = (avg_loss * (window - 1) + losses[i]) / window
        out.append(_rsi_value(avg_gain, avg_loss))
    return out


@dataclass(frozen=True)
class MacdResult:
    macd_line: list[float]
    signal_line: list[float]
    histogram: list[float]


def macd(
    prices: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9
) -> MacdResult | NotComputable:
    if fast >= slow:
        return NotComputable(reason="fast_window_must_be_less_than_slow", missing=[])
    fast_ema = ema(prices, fast)
    slow_ema = ema(prices, slow)
    if isinstance(fast_ema, NotComputable) or isinstance(slow_ema, NotComputable):
        return NotComputable(reason=f"need_at_least_{slow}_prices", missing=["prices"])
    # Align: fast_ema is longer (starts earlier) than slow_ema by (slow - fast) points.
    offset = len(fast_ema) - len(slow_ema)
    macd_line = [f - s for f, s in zip(fast_ema[offset:], slow_ema, strict=True)]
    signal_line_result = ema(macd_line, signal)
    if isinstance(signal_line_result, NotComputable):
        return NotComputable(reason=f"need_at_least_{slow + signal}_prices", missing=["prices"])
    signal_offset = len(macd_line) - len(signal_line_result)
    aligned_macd = macd_line[signal_offset:]
    histogram = [m - s for m, s in zip(aligned_macd, signal_line_result, strict=True)]
    return MacdResult(macd_line=aligned_macd, signal_line=signal_line_result, histogram=histogram)


def atr(
    high: Sequence[float], low: Sequence[float], close: Sequence[float], window: int = 14
) -> list[float] | NotComputable:
    """Average True Range (Wilder-smoothed), `window` daily bars."""
    if not (len(high) == len(low) == len(close)):
        return NotComputable(reason="ohlc_series_length_mismatch", missing=[])
    h, l_, c = _clean(high), _clean(low), _clean(close)
    if h is None or l_ is None or c is None or len(c) < window + 1:
        return NotComputable(
            reason=f"need_at_least_{window + 1}_bars", missing=["high", "low", "close"]
        )
    prev_close = c[:-1]
    true_range = np.maximum(
        h[1:] - l_[1:],
        np.maximum(np.abs(h[1:] - prev_close), np.abs(l_[1:] - prev_close)),
    )
    seed = float(np.mean(true_range[:window]))
    out = [seed]
    for tr in true_range[window:]:
        out.append((out[-1] * (window - 1) + float(tr)) / window)
    return out


@dataclass(frozen=True)
class BollingerBands:
    middle: list[float]
    upper: list[float]
    lower: list[float]


def bollinger_bands(
    prices: Sequence[float], window: int = 20, num_std: float = 2.0
) -> BollingerBands | NotComputable:
    arr = _clean(prices)
    if arr is None or len(arr) < window:
        return NotComputable(reason=f"need_at_least_{window}_prices", missing=["prices"])
    middle = []
    upper = []
    lower = []
    for i in range(window - 1, len(arr)):
        window_slice = arr[i - window + 1 : i + 1]
        mean = float(np.mean(window_slice))
        std = float(np.std(window_slice, ddof=0))
        middle.append(mean)
        upper.append(mean + num_std * std)
        lower.append(mean - num_std * std)
    return BollingerBands(middle=middle, upper=upper, lower=lower)


def realized_volatility(
    returns: Sequence[float], periods_per_year: int = 252
) -> float | NotComputable:
    """Annualized standard deviation of a simple-return series."""
    arr = _clean(returns)
    if arr is None or len(arr) < 2:
        return NotComputable(reason="need_at_least_2_returns", missing=["returns"])
    return float(np.std(arr, ddof=1) * np.sqrt(periods_per_year))


def downside_volatility(
    returns: Sequence[float], mar: float = 0.0, periods_per_year: int = 252
) -> float | NotComputable:
    """Annualized standard deviation of returns below a minimum acceptable return
    (MAR, default 0). Returns 0.0 (not NotComputable) if no period fell below the MAR —
    that is a real answer ("no observed downside"), not a missing one.
    """
    arr = _clean(returns)
    if arr is None or len(arr) < 2:
        return NotComputable(reason="need_at_least_2_returns", missing=["returns"])
    downside = arr[arr < mar] - mar
    if downside.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(downside**2)) * np.sqrt(periods_per_year))


def drawdown_series(prices: Sequence[float]) -> list[float] | NotComputable:
    """Running decline from the running peak, as a fraction (<= 0)."""
    arr = _clean(prices)
    if arr is None or len(arr) < 1:
        return NotComputable(reason="need_at_least_1_price", missing=["prices"])
    running_peak = np.maximum.accumulate(arr)
    return list(arr / running_peak - 1.0)


def max_drawdown(prices: Sequence[float]) -> float | NotComputable:
    series = drawdown_series(prices)
    if isinstance(series, NotComputable):
        return series
    return float(min(series))


def volume_trend(
    volumes: Sequence[float], short_window: int = 5, long_window: int = 20
) -> list[float] | NotComputable:
    """Ratio of a short-window average volume to a long-window average volume, minus 1:
    positive means recent volume is running above its longer-run average.
    """
    if short_window >= long_window:
        return NotComputable(reason="short_window_must_be_less_than_long", missing=[])
    short_sma = sma(volumes, short_window)
    long_sma = sma(volumes, long_window)
    if isinstance(short_sma, NotComputable) or isinstance(long_sma, NotComputable):
        return NotComputable(reason=f"need_at_least_{long_window}_volumes", missing=["volumes"])
    offset = len(short_sma) - len(long_sma)
    return [
        s / l_ - 1.0 if l_ != 0 else 0.0 for s, l_ in zip(short_sma[offset:], long_sma, strict=True)
    ]
