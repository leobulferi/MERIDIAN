"""Portfolio/risk metrics: volatility, risk-adjusted return ratios, historical VaR/ES,
correlation, and concentration. Historical VaR/Expected Shortfall follow the same <= 0
("loss") sign convention as drawdown — see the module docstring in
`meridian_backend.quant`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from meridian_backend.quant.indicators import downside_volatility, realized_volatility
from meridian_backend.quant.returns import annualized_return
from meridian_backend.quant.types import NotComputable


def portfolio_volatility(
    weights: Sequence[float], annualized_cov_matrix: Sequence[Sequence[float]]
) -> float | NotComputable:
    """`sqrt(w^T . Cov . w)`. `annualized_cov_matrix` must already be annualized (e.g.
    the covariance of daily returns scaled by `periods_per_year`) — this function does
    no further scaling.
    """
    w = np.asarray(weights, dtype=float)
    if w.size == 0:
        return NotComputable(reason="need_at_least_1_weight", missing=["weights"])
    cov = np.asarray(annualized_cov_matrix, dtype=float)
    if cov.shape != (w.size, w.size):
        return NotComputable(reason="covariance_matrix_shape_mismatch", missing=[])
    if np.any(np.isnan(w)) or np.any(np.isnan(cov)):
        return NotComputable(reason="inputs_contain_nan", missing=[])
    variance = float(w @ cov @ w)
    if variance < 0:
        # Only possible from a non-PSD (e.g. inconsistent/estimated) covariance matrix.
        return NotComputable(reason="negative_variance_non_psd_covariance", missing=[])
    return float(np.sqrt(variance))


def sharpe_ratio(
    returns: Sequence[float], risk_free_rate: float = 0.0, periods_per_year: int = 252
) -> float | NotComputable:
    vol = realized_volatility(returns, periods_per_year)
    if isinstance(vol, NotComputable):
        return vol
    if vol == 0:
        return NotComputable(reason="zero_volatility", missing=[])
    ann_return = annualized_return(returns, periods_per_year)
    if isinstance(ann_return, NotComputable):
        return ann_return
    return (ann_return - risk_free_rate) / vol


def sortino_ratio(
    returns: Sequence[float], risk_free_rate: float = 0.0, periods_per_year: int = 252
) -> float | NotComputable:
    downside = downside_volatility(returns, mar=0.0, periods_per_year=periods_per_year)
    if isinstance(downside, NotComputable):
        return downside
    if downside == 0:
        return NotComputable(reason="zero_downside_volatility", missing=[])
    ann_return = annualized_return(returns, periods_per_year)
    if isinstance(ann_return, NotComputable):
        return ann_return
    return (ann_return - risk_free_rate) / downside


def calmar_ratio(
    annualized_return_value: float, max_drawdown_value: float
) -> float | NotComputable:
    """`annualized_return / |max_drawdown|`. `max_drawdown_value` must be <= 0
    (this module's convention)."""
    if max_drawdown_value > 0:
        return NotComputable(reason="max_drawdown_must_be_non_positive", missing=[])
    if max_drawdown_value == 0:
        return NotComputable(reason="zero_drawdown", missing=[])
    return annualized_return_value / abs(max_drawdown_value)


MIN_RETURNS_FOR_VAR = 20


def historical_var(returns: Sequence[float], confidence: float = 0.95) -> float | NotComputable:
    """Historical VaR at `confidence` (e.g. 0.95 -> the 5th percentile historical
    return). <= 0 by convention: a loss. Needs a reasonably sized sample to make a tail
    percentile meaningful.
    """
    if not (0.0 < confidence < 1.0):
        return NotComputable(reason="confidence_must_be_between_0_and_1", missing=[])
    arr = np.asarray(returns, dtype=float)
    if arr.size < MIN_RETURNS_FOR_VAR or np.any(np.isnan(arr)):
        return NotComputable(
            reason=f"need_at_least_{MIN_RETURNS_FOR_VAR}_returns", missing=["returns"]
        )
    percentile = (1.0 - confidence) * 100
    return float(np.percentile(arr, percentile))


def expected_shortfall(returns: Sequence[float], confidence: float = 0.95) -> float | NotComputable:
    """Mean of the returns at or below the historical VaR threshold — the average loss
    in the worst `1 - confidence` tail. <= 0 by convention.
    """
    var = historical_var(returns, confidence)
    if isinstance(var, NotComputable):
        return var
    arr = np.asarray(returns, dtype=float)
    tail = arr[arr <= var]
    if tail.size == 0:
        return var
    return float(np.mean(tail))


MIN_OBSERVATIONS_FOR_CORRELATION = 10


def correlation_matrix(
    returns_by_symbol: Mapping[str, Sequence[float]],
) -> dict[str, dict[str, float]] | NotComputable:
    """Pairwise Pearson correlation of aligned (same-length, same-order) return series.
    Requires at least 2 symbols and a minimum overlapping sample size.
    """
    if len(returns_by_symbol) < 2:
        return NotComputable(reason="need_at_least_2_symbols", missing=["returns_by_symbol"])
    lengths = {len(v) for v in returns_by_symbol.values()}
    if len(lengths) != 1:
        return NotComputable(reason="return_series_length_mismatch", missing=[])
    n = lengths.pop()
    if n < MIN_OBSERVATIONS_FOR_CORRELATION:
        return NotComputable(
            reason=f"need_at_least_{MIN_OBSERVATIONS_FOR_CORRELATION}_observations",
            missing=["returns_by_symbol"],
        )
    frame = pd.DataFrame(returns_by_symbol)
    if frame.isna().any().any():
        return NotComputable(reason="returns_contain_nan", missing=[])
    corr = frame.corr(method="pearson")
    return {row: {col: float(corr.loc[row, col]) for col in corr.columns} for row in corr.index}


def concentration_top_n(weights: Sequence[float], n: int) -> float | NotComputable:
    """Sum of the `n` largest fractional weights (weights should sum to ~1)."""
    if n < 1:
        return NotComputable(reason="n_must_be_positive", missing=[])
    if len(weights) == 0:
        return NotComputable(reason="need_at_least_1_weight", missing=["weights"])
    arr = np.asarray(weights, dtype=float)
    if np.any(np.isnan(arr)):
        return NotComputable(reason="weights_contain_nan", missing=["weights"])
    top = np.sort(arr)[::-1][:n]
    return float(np.sum(top))


def hhi(weights: Sequence[float]) -> float | NotComputable:
    """Herfindahl-Hirschman Index on the 0-1 scale: `sum(w_i ** 2)` for fractional
    weights. 1/N (perfectly diversified across N) to 1.0 (fully concentrated).
    """
    if len(weights) == 0:
        return NotComputable(reason="need_at_least_1_weight", missing=["weights"])
    arr = np.asarray(weights, dtype=float)
    if np.any(np.isnan(arr)):
        return NotComputable(reason="weights_contain_nan", missing=["weights"])
    return float(np.sum(arr**2))


def correlation_clusters(
    correlation: dict[str, dict[str, float]], threshold: float = 0.7
) -> list[list[str]]:
    """Simple threshold grouping (union-find): symbols end up in the same cluster if
    they're directly or transitively linked by a pairwise correlation whose absolute
    value exceeds `threshold`. This is a documented heuristic, not a statistically fitted
    clustering method.
    """
    symbols = list(correlation.keys())
    parent = {s: s for s in symbols}

    def find(s: str) -> str:
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for i, a in enumerate(symbols):
        for b in symbols[i + 1 :]:
            if abs(correlation.get(a, {}).get(b, 0.0)) > threshold:
                union(a, b)

    groups: dict[str, list[str]] = {}
    for s in symbols:
        groups.setdefault(find(s), []).append(s)
    return [sorted(members) for members in groups.values() if len(members) > 0]
