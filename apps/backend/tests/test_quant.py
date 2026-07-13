"""Known-value and property tests for the pure quant library (CLAUDE.md Phase 4 §5):
hand-computed fixtures for every metric, plus invariants (max drawdown <= 0, historical
VaR/ES <= 0, NotComputable on undersized/invalid input instead of a fabricated number).
"""

from __future__ import annotations

from datetime import date

import pytest

from meridian_backend.quant import indicators, returns, risk, xirr
from meridian_backend.quant.types import NotComputable

# --- returns.py ---


def test_simple_returns_known_values() -> None:
    result = returns.simple_returns([100, 110, 99])
    assert result == pytest.approx([0.10, -0.10])


def test_simple_returns_not_computable_below_minimum() -> None:
    result = returns.simple_returns([100])
    assert isinstance(result, NotComputable)
    assert result.reason == "need_at_least_2_prices"


def test_simple_returns_not_computable_on_non_positive_price() -> None:
    result = returns.simple_returns([100, 0, 50])
    assert isinstance(result, NotComputable)


def test_log_returns_known_value() -> None:
    result = returns.log_returns([100, 110])
    assert result == pytest.approx([0.0953101798], rel=1e-6)


def test_cumulative_return_known_value() -> None:
    assert returns.cumulative_return([100, 121]) == pytest.approx(0.21)


def test_annualized_return_known_value() -> None:
    # Two 10% half-year periods compounded and annualized over 1 year -> 21%.
    assert returns.annualized_return([0.10, 0.10], periods_per_year=2) == pytest.approx(0.21)


def test_annualized_return_not_computable_on_total_wipeout() -> None:
    result = returns.annualized_return([-1.0], periods_per_year=252)
    assert isinstance(result, NotComputable)


def test_benchmark_relative_return_known_value() -> None:
    result = returns.benchmark_relative_return([0.05, 0.02], [0.03, 0.03])
    assert result == pytest.approx([0.02, -0.01])


def test_benchmark_relative_return_length_mismatch_not_computable() -> None:
    result = returns.benchmark_relative_return([0.01], [0.01, 0.02])
    assert isinstance(result, NotComputable)


# --- indicators.py ---


def test_sma_known_value() -> None:
    assert indicators.sma([1, 2, 3, 4, 5], window=3) == pytest.approx([2.0, 3.0, 4.0])


def test_sma_not_computable_too_short() -> None:
    result = indicators.sma([1, 2], window=3)
    assert isinstance(result, NotComputable)


def test_ema_known_value() -> None:
    # alpha = 2/(3+1) = 0.5; seed = mean([1,2,3]) = 2.0
    result = indicators.ema([1, 2, 3, 4, 5], window=3)
    assert result == pytest.approx([2.0, 3.0, 4.0])


def test_momentum_known_value() -> None:
    result = indicators.momentum([100, 105, 110, 120], window=1)
    assert result == pytest.approx([0.05, 0.047619048, 0.090909091], rel=1e-6)


def test_rsi_all_gains_is_100() -> None:
    prices = list(range(1, 17))  # strictly increasing -> no losses at all
    result = indicators.rsi(prices, window=14)
    assert result == pytest.approx([100.0, 100.0])


def test_rsi_not_computable_too_short() -> None:
    result = indicators.rsi([1, 2, 3], window=14)
    assert isinstance(result, NotComputable)


def test_macd_shape_and_not_computable() -> None:
    prices = [float(100 + i) for i in range(40)]  # strictly increasing trend
    result = indicators.macd(prices, fast=12, slow=26, signal=9)
    assert not isinstance(result, NotComputable)
    assert len(result.macd_line) == len(result.signal_line) == len(result.histogram)
    # A steady uptrend: fast EMA stays above slow EMA -> positive MACD line throughout.
    assert all(v > 0 for v in result.macd_line)

    assert isinstance(indicators.macd([1, 2, 3], fast=12, slow=26, signal=9), NotComputable)


def test_atr_known_value() -> None:
    result = indicators.atr(high=[10, 10, 10], low=[8, 8, 8], close=[9, 9, 9], window=1)
    assert result == pytest.approx([2.0, 2.0])


def test_bollinger_bands_known_value() -> None:
    result = indicators.bollinger_bands([1, 2, 3, 4, 5], window=3, num_std=1.0)
    assert not isinstance(result, NotComputable)
    assert result.middle == pytest.approx([2.0, 3.0, 4.0])
    std = (2.0 / 3) ** 0.5
    assert result.upper == pytest.approx([2 + std, 3 + std, 4 + std])
    assert result.lower == pytest.approx([2 - std, 3 - std, 4 - std])


def test_realized_volatility_known_value() -> None:
    result = indicators.realized_volatility([0.01, -0.01, 0.02, -0.02], periods_per_year=252)
    assert result == pytest.approx(0.28982, rel=1e-3)


def test_downside_volatility_known_value() -> None:
    result = indicators.downside_volatility(
        [0.01, -0.01, 0.02, -0.02], mar=0.0, periods_per_year=252
    )
    assert result == pytest.approx(0.25100, rel=1e-3)


def test_downside_volatility_is_zero_with_no_downside_observations() -> None:
    result = indicators.downside_volatility([0.01, 0.02, 0.03], mar=0.0)
    assert result == 0.0


def test_drawdown_series_and_max_drawdown_known_value() -> None:
    series = indicators.drawdown_series([100, 120, 90, 110])
    assert series == pytest.approx([0.0, 0.0, -0.25, -0.0833333], rel=1e-5)
    assert indicators.max_drawdown([100, 120, 90, 110]) == pytest.approx(-0.25)


def test_max_drawdown_is_always_non_positive() -> None:
    for prices in ([100, 110, 120, 130], [100, 90, 80], [50, 50, 50]):
        result = indicators.max_drawdown(prices)
        assert not isinstance(result, NotComputable)
        assert result <= 0.0


def test_volume_trend_known_value() -> None:
    volumes = list(range(1, 21))  # 1..20
    result = indicators.volume_trend(volumes, short_window=5, long_window=20)
    assert result == pytest.approx([18.0 / 10.5 - 1.0])


# --- risk.py ---


def test_calmar_ratio_known_value() -> None:
    assert risk.calmar_ratio(0.10, -0.20) == pytest.approx(0.5)


def test_calmar_ratio_not_computable_on_positive_drawdown_input() -> None:
    assert isinstance(risk.calmar_ratio(0.10, 0.05), NotComputable)


def test_historical_var_and_expected_shortfall_known_value_constant_series() -> None:
    constant_losses = [-0.01] * 20
    var = risk.historical_var(constant_losses, confidence=0.95)
    es = risk.expected_shortfall(constant_losses, confidence=0.95)
    assert var == pytest.approx(-0.01)
    assert es == pytest.approx(-0.01)


def test_historical_var_is_always_non_positive_for_mixed_returns() -> None:
    returns_sample = [0.01, -0.02, 0.03, -0.01, 0.0] * 5  # 25 observations
    var = risk.historical_var(returns_sample, confidence=0.95)
    assert not isinstance(var, NotComputable)
    assert var <= 0.0


def test_historical_var_not_computable_below_minimum_sample() -> None:
    result = risk.historical_var([-0.01] * 5, confidence=0.95)
    assert isinstance(result, NotComputable)


def test_correlation_matrix_known_values() -> None:
    a = [0.01, 0.02, -0.01, 0.03, 0.01, 0.02, -0.01, 0.03, 0.01, 0.02]
    b = list(a)  # identical -> correlation 1.0
    c = [-v for v in a]  # exact opposite -> correlation -1.0
    result = risk.correlation_matrix({"A": a, "B": b, "C": c})
    assert not isinstance(result, NotComputable)
    assert result["A"]["B"] == pytest.approx(1.0)
    assert result["A"]["C"] == pytest.approx(-1.0)
    assert result["A"]["A"] == pytest.approx(1.0)


def test_correlation_matrix_not_computable_with_one_symbol() -> None:
    result = risk.correlation_matrix({"A": [0.01, 0.02, 0.03] * 5})
    assert isinstance(result, NotComputable)


def test_correlation_clusters_groups_by_threshold() -> None:
    correlation = {
        "A": {"A": 1.0, "B": 0.9, "C": 0.1},
        "B": {"A": 0.9, "B": 1.0, "C": 0.2},
        "C": {"A": 0.1, "B": 0.2, "C": 1.0},
    }
    clusters = risk.correlation_clusters(correlation, threshold=0.7)
    assert sorted(clusters) == [["A", "B"], ["C"]]


def test_concentration_top_n_known_value() -> None:
    assert risk.concentration_top_n([0.5, 0.3, 0.1, 0.1], n=2) == pytest.approx(0.8)


def test_hhi_known_values() -> None:
    assert risk.hhi([0.5, 0.5]) == pytest.approx(0.5)
    assert risk.hhi([0.25, 0.25, 0.25, 0.25]) == pytest.approx(0.25)


def test_hhi_not_computable_on_empty_weights() -> None:
    assert isinstance(risk.hhi([]), NotComputable)


# --- xirr.py ---


def test_xirr_known_value_one_year_ten_percent() -> None:
    cash_flows = [(date(2020, 1, 1), -1000.0), (date(2021, 1, 1), 1100.0)]
    result = xirr.xirr(cash_flows)
    assert not isinstance(result, NotComputable)
    assert result == pytest.approx(0.09977, rel=1e-3)


def test_xirr_not_computable_without_both_signs() -> None:
    result = xirr.xirr([(date(2020, 1, 1), -1000.0), (date(2021, 1, 1), -500.0)])
    assert isinstance(result, NotComputable)


def test_xirr_not_computable_with_fewer_than_two_flows() -> None:
    result = xirr.xirr([(date(2020, 1, 1), -1000.0)])
    assert isinstance(result, NotComputable)
