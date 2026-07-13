"""Static glossary term registry (CLAUDE.md Phase 4 §13). Reference content, not user
data, so it's a plain committed list rather than a DB table/migration — text (beginner
definition, why it matters, limitation, example) lives in the frontend's `glossary.*`
i18n namespace, keyed by `term_id`, following the app's existing namespace-per-concept
convention. This module only carries the term ids, categories, and formulas (language-
agnostic).
"""

from __future__ import annotations

from meridian_backend.domain.schemas.glossary import GlossaryEntry

GLOSSARY: list[GlossaryEntry] = [
    GlossaryEntry(term_id="return", category="returns", formula="(P1 - P0) / P0"),
    GlossaryEntry(term_id="annualized_return", category="returns", formula="(1+r)^(periods/n) - 1"),
    GlossaryEntry(term_id="volatility", category="risk", formula="stdev(returns) * sqrt(252)"),
    GlossaryEntry(term_id="drawdown", category="risk", formula="price / running_max(price) - 1"),
    GlossaryEntry(term_id="max_drawdown", category="risk"),
    GlossaryEntry(term_id="sharpe_ratio", category="risk", formula="(return - rf) / volatility"),
    GlossaryEntry(
        term_id="sortino_ratio", category="risk", formula="(return - rf) / downside_volatility"
    ),
    GlossaryEntry(
        term_id="calmar_ratio", category="risk", formula="annualized_return / |max_drawdown|"
    ),
    GlossaryEntry(term_id="var", category="risk", formula="5th percentile of historical returns"),
    GlossaryEntry(
        term_id="expected_shortfall",
        category="risk",
        formula="mean(returns <= VaR)",
    ),
    GlossaryEntry(
        term_id="rsi", category="indicators", formula="100 - 100/(1 + avg_gain/avg_loss)"
    ),
    GlossaryEntry(term_id="macd", category="indicators", formula="EMA(12) - EMA(26)"),
    GlossaryEntry(term_id="atr", category="indicators", formula="Wilder-smoothed true range"),
    GlossaryEntry(
        term_id="bollinger_bands", category="indicators", formula="SMA(n) +/- k * stdev(n)"
    ),
    GlossaryEntry(term_id="moving_average", category="indicators", formula="mean(last n prices)"),
    GlossaryEntry(term_id="momentum", category="indicators", formula="P(t)/P(t-n) - 1"),
    GlossaryEntry(term_id="diversification", category="portfolio"),
    GlossaryEntry(term_id="correlation", category="portfolio", formula="-1 to +1"),
    GlossaryEntry(term_id="concentration", category="portfolio", formula="top-N weight, HHI"),
    GlossaryEntry(term_id="xirr", category="portfolio", formula="money-weighted rate of return"),
    GlossaryEntry(term_id="confidence", category="decisions"),
    GlossaryEntry(term_id="freshness", category="decisions"),
]


def list_glossary() -> list[GlossaryEntry]:
    return GLOSSARY
