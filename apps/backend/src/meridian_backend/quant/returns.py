"""Simple/log/cumulative/annualized returns, and benchmark-relative return."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from meridian_backend.quant.types import NotComputable

MIN_PRICES_FOR_RETURNS = 2


def _validate_prices(prices: Sequence[float]) -> NotComputable | None:
    if len(prices) < MIN_PRICES_FOR_RETURNS:
        return NotComputable(
            reason=f"need_at_least_{MIN_PRICES_FOR_RETURNS}_prices",
            missing=["prices"],
        )
    arr = np.asarray(prices, dtype=float)
    if np.any(np.isnan(arr)):
        return NotComputable(reason="prices_contain_nan", missing=["prices"])
    if np.any(arr <= 0):
        return NotComputable(reason="prices_must_be_positive", missing=["prices"])
    return None


def simple_returns(prices: Sequence[float]) -> list[float] | NotComputable:
    """`(p[t] - p[t-1]) / p[t-1]` for each consecutive pair."""
    error = _validate_prices(prices)
    if error is not None:
        return error
    arr = np.asarray(prices, dtype=float)
    return list((arr[1:] - arr[:-1]) / arr[:-1])


def log_returns(prices: Sequence[float]) -> list[float] | NotComputable:
    """`ln(p[t] / p[t-1])` for each consecutive pair."""
    error = _validate_prices(prices)
    if error is not None:
        return error
    arr = np.asarray(prices, dtype=float)
    return list(np.log(arr[1:] / arr[:-1]))


def cumulative_return(prices: Sequence[float]) -> float | NotComputable:
    """Total return over the whole series: `p[-1] / p[0] - 1`."""
    error = _validate_prices(prices)
    if error is not None:
        return error
    return float(prices[-1] / prices[0] - 1.0)


def annualized_return(returns: Sequence[float], periods_per_year: int) -> float | NotComputable:
    """Geometric (compounded) annualization of a simple-return series:
    `prod(1 + r) ** (periods_per_year / n) - 1`.
    """
    if len(returns) < 1:
        return NotComputable(reason="need_at_least_1_return", missing=["returns"])
    arr = np.asarray(returns, dtype=float)
    if np.any(np.isnan(arr)):
        return NotComputable(reason="returns_contain_nan", missing=["returns"])
    growth = np.prod(1.0 + arr)
    if growth <= 0:
        # A -100% (or worse, impossible-in-practice) period return makes annualizing
        # via a fractional power ill-defined on the reals.
        return NotComputable(reason="cumulative_growth_non_positive", missing=[])
    n = len(arr)
    return float(growth ** (periods_per_year / n) - 1.0)


def benchmark_relative_return(
    returns: Sequence[float], benchmark_returns: Sequence[float]
) -> list[float] | NotComputable:
    """Per-period excess return `r[t] - b[t]`. Requires equal-length, aligned series."""
    if len(returns) == 0 or len(benchmark_returns) == 0:
        return NotComputable(reason="empty_return_series", missing=["returns"])
    if len(returns) != len(benchmark_returns):
        return NotComputable(
            reason="return_series_length_mismatch",
            missing=["benchmark_returns"],
        )
    arr = np.asarray(returns, dtype=float)
    bench = np.asarray(benchmark_returns, dtype=float)
    if np.any(np.isnan(arr)) or np.any(np.isnan(bench)):
        return NotComputable(reason="returns_contain_nan", missing=[])
    return list(arr - bench)
