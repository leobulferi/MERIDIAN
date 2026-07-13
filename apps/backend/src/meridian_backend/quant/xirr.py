"""Money-weighted return (XIRR): solves for the annualized rate that discounts a series
of dated cash flows to a net present value of zero. Used by the portfolio analysis
service for "performance since inception" — see docs/QUANT_MODELS.md for the exact
cash-flow convention (external deposits/withdrawals plus a final synthetic "current
value" flow).
"""

from __future__ import annotations

from datetime import date

from scipy.optimize import brentq

from meridian_backend.quant.types import NotComputable

_MIN_RATE = -0.9999  # -99.99%/yr: brentq needs a finite lower bracket bound
_MAX_RATE = 10.0  # +1000%/yr: a generous upper bound for pathological but real inputs
_DAYS_PER_YEAR = 365.25


def _npv(rate: float, cash_flows: list[tuple[date, float]], t0: date) -> float:
    return float(
        sum(
            amount / (1.0 + rate) ** ((flow_date - t0).days / _DAYS_PER_YEAR)
            for flow_date, amount in cash_flows
        )
    )


def xirr(cash_flows: list[tuple[date, float]]) -> float | NotComputable:
    """`cash_flows`: list of (date, amount) — negative for money leaving the investor's
    pocket (deposits), positive for money returning to it (withdrawals, and a final
    "current value" flow dated today). Requires at least one negative and one positive
    flow (otherwise there's no rate that could reconcile them) and a sign change of NPV
    across the search bracket for `brentq` to find a root.
    """
    if len(cash_flows) < 2:
        return NotComputable(reason="need_at_least_2_cash_flows", missing=["cash_flows"])
    amounts = [amount for _, amount in cash_flows]
    if not (any(a < 0 for a in amounts) and any(a > 0 for a in amounts)):
        return NotComputable(
            reason="need_both_positive_and_negative_cash_flows", missing=["cash_flows"]
        )
    t0 = min(d for d, _ in cash_flows)

    npv_low = _npv(_MIN_RATE, cash_flows, t0)
    npv_high = _npv(_MAX_RATE, cash_flows, t0)
    if npv_low == 0:
        return _MIN_RATE
    if npv_high == 0:
        return _MAX_RATE
    if (npv_low > 0) == (npv_high > 0):
        return NotComputable(reason="no_root_in_search_bracket", missing=[])

    try:
        rate = brentq(_npv, _MIN_RATE, _MAX_RATE, args=(cash_flows, t0), xtol=1e-8)
    except (ValueError, RuntimeError):
        return NotComputable(reason="solver_did_not_converge", missing=[])
    return float(rate)
