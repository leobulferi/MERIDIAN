# Quant Models (as of Phase 4 / v0.1)

This documents exactly what the quant library and decision engine compute, the
conventions they follow, and their documented limitations. It is written to be readable
by the beginner-facing glossary (`docs/../apps/frontend/src/i18n/locales/*/common.json`,
`glossary.*` namespace) as well as by anyone auditing the code. Nothing described here
is aspirational — every formula below has a matching implementation and a known-value
test in `apps/backend/tests/test_quant.py` / `test_decision_models.py`.

## 1. Conventions

- **Returns** (`quant/returns.py`) are *simple* returns `(p[t] - p[t-1]) / p[t-1]` unless
  a function name says "log" (`log_returns`, `ln(p[t]/p[t-1])`).
- **Drawdown** (`quant/indicators.py: drawdown_series`, `max_drawdown`) is `price /
  running_max(price) - 1`, always **≤ 0**. A decline is negative, by convention.
- **Historical VaR / Expected Shortfall** (`quant/risk.py`) follow the *same* ≤ 0
  convention as drawdown: VaR at 95% confidence is the 5th percentile of the historical
  return distribution; Expected Shortfall is the mean of the returns at or below that
  threshold. Both are losses, reported as negative numbers — never flipped to a positive
  "amount at risk."
- **HHI** (Herfindahl-Hirschman Index, `quant/risk.py: hhi`) is on the **0-1 scale**
  (`sum(w_i ** 2)` for fractional weights), not the 0-10,000 scale some finance texts
  use. 1/N is a perfectly diversified N-position portfolio; 1.0 is fully concentrated in
  one position.
- **Minimum sample sizes** are enforced per function (e.g. 2 prices for a return, 20
  observations for historical VaR/ES, 60 daily bars for the trend/volatility decision
  models, 126 for momentum). Under-sized input returns a typed
  `NotComputable(reason, missing)` — never a partially-correct or extrapolated number
  (CLAUDE.md §1/§6).

## 2. Quant library (`apps/backend/src/meridian_backend/quant/`)

Pure functions, no I/O, no DB access. Every function's return type is explicitly
`float | NotComputable`, `list[float] | NotComputable`, etc.

| Module | Functions |
|---|---|
| `returns.py` | `simple_returns`, `log_returns`, `cumulative_return`, `annualized_return` (geometric: `prod(1+r) ** (periods_per_year/n) - 1`), `benchmark_relative_return` |
| `indicators.py` | `sma`, `ema` (seed = SMA of the first window, then standard recursive smoothing, α=2/(n+1)), `momentum` (rate of change `p[t]/p[t-n]-1`), `rsi` (Wilder-smoothed), `macd` (`EMA(fast) - EMA(slow)`, plus its own signal-line EMA and histogram), `atr` (Wilder-smoothed true range), `bollinger_bands` (`SMA(n) ± k·stdev(n)`), `realized_volatility` (annualized stdev of returns), `downside_volatility` (annualized stdev of returns below a minimum acceptable return, MAR — 0.0, not `NotComputable`, if no period fell below the MAR), `drawdown_series`/`max_drawdown`, `volume_trend` |
| `risk.py` | `portfolio_volatility` (`sqrt(wᵀ·Cov·w)`, expects an already-annualized covariance matrix), `sharpe_ratio`, `sortino_ratio`, `calmar_ratio`, `historical_var`, `expected_shortfall`, `correlation_matrix` (Pearson, via pandas), `correlation_clusters` (union-find threshold grouping, default `|r| > 0.7` — a documented heuristic, not a statistically fitted clustering method), `concentration_top_n`, `hhi` |
| `xirr.py` | `xirr` — money-weighted return via `scipy.optimize.brentq`, bracketed in [-99.99%, +1000%]/yr; `NotComputable` if the bracket doesn't contain a root or fewer than one positive and one negative cash flow exist |

## 3. Portfolio analysis (`domain/services/analysis_service.py`)

- **Performance since inception**: real XIRR (not a label-only approximation). Cash
  flows = external `DEPOSIT`/`WITHDRAWAL` transactions in the portfolio's base currency
  (BUY/SELL are internal to the portfolio and excluded) plus the current total value
  (base currency) as a final synthetic flow dated today. `NotComputable` if the
  portfolio holds value in more than one currency (no FX conversion in v0.1), if there
  are no external cash flows, or if the solver doesn't converge.
- **Risk metrics**: built from a portfolio-level daily return series = **today's**
  position weights applied statically to each position's historical daily returns
  (bounded to `HISTORY_WINDOW_DAYS = 252`, ~1 trading year, per CLAUDE.md §3's bounded
  data windows). This is a **static current-weight approximation**, not a
  historically-rebalanced index — v0.1 doesn't store historical weight snapshots.
  Positions without price history are excluded and listed in `not_computable`; if fewer
  than 2 positions have history, portfolio risk metrics are `NotComputable` outright.
- **Concentration**: top-3 weight and HHI from current market-value weights (cost-basis
  fallback per-position, matching the dashboard's own valuation rule).
- **Correlation clusters**: pairwise return correlation, threshold-grouped at `|r| >
  0.7`.
- **Distance from goals**: future value of current holdings + a monthly-contribution
  annuity, compounded monthly at `ASSUMED_ANNUAL_RETURN_PCT = 4.0` — **a documented,
  conservative, fixed assumption, not derived from the user's own portfolio** (which
  would overstate confidence in a self-referential way) and **not a forecast**. This
  replaces `profile_service._required()`'s cruder contribution-coverage-ratio proxy for
  the purpose of goal-distance display (the willingness/ability/required `RiskLevel`
  triad itself is unchanged). Status is `ahead` (≥105% of target), `on_track`
  (95-105%), or `behind` (<95%).
- **Data quality summary**: the average `quality_score` across all price data actually
  used, bucketed into `good` (≥0.8) / `degraded` (≥0.5) / `poor` (<0.5) / `unknown` (no
  priced positions).

## 4. Decision engine (`apps/backend/src/meridian_backend/decisions/`)

Five deliberately simple, transparent model modules (not the full spec's 21-family
system) — each a pure function returning `ModelResult | NotComputable`:

| Model | Inputs | Logic |
|---|---|---|
| **Trend** (`trend_model`) | daily closes | Price vs SMA50 vs SMA200 regime: `price > SMA50 > SMA200` → bullish (+1.0); `price < SMA50 < SMA200` → bearish (-1.0); otherwise neutral (0.0). Needs ≥60 bars; full confidence (0.85) needs ≥201 bars, else reduced (0.5) using whatever's available as the "long" window. |
| **Momentum** (`momentum_model`) | daily closes | Risk-adjusted return over the last ≤252 (≥126 required) trading days: `sharpe_ratio(period_returns)`, clamped to [-1,1] after dividing by a scale of 2.0 (a Sharpe of ±2.0 maps to a full ±1.0 score). |
| **Volatility state** (`volatility_state_model`) | daily closes | Ratio of 21-day realized volatility to the full-window (≤252-day) realized volatility. Elevated (ratio ≥1.5) → score -0.6 (a caution signal, **not** a directional view — `direction` stays `"neutral"`); low (ratio ≤0.7) → +0.2; normal → 0.0. Needs ≥60 bars. |
| **Portfolio fit** (`portfolio_fit_model`) | current position weight %, weight cap % | At/beyond the cap → -1.0 (hard concentration breach); within 75% of the cap → -0.4; otherwise +0.3 (diversifying). The cap itself scales with the profile's `required` `RiskLevel`: 5% (LOW) / 8% (MEDIUM) / 12% (HIGH), defaulting to 5% (most conservative) if the profile is incomplete. |
| **Data confidence** (`data_confidence_model`) | quote provenance (freshness, quality_score, source_type) | Always computable, `direction="neutral"`, `score=0.0` — it contributes no directional signal, only a confidence value: `quality_score` capped at 0.5 for DEMO/SIMULATED, 0.7 for CACHED, uncapped otherwise. |

### Ensemble (`ensemble.py`)

Documented fixed weights, no ML/adaptation:

```
combined_score = Σ weight_i · score_i   over the computable subset of
                  {trend: 0.30, momentum: 0.30, volatility: 0.15, portfolio_fit: 0.25}
                  renormalized over whatever's actually computable
```

Missing models are listed (`missing_models`) and their weight is excluded, not
zero-filled. Action thresholds on `combined_score`:

| Range | Action |
|---|---|
| ≥ 0.5 | BUY |
| [0.15, 0.5) | BUY_GRADUALLY |
| (-0.15, 0.15) | HOLD |
| (-0.5, -0.15] | REDUCE |
| ≤ -0.5 | SELL |
| (no computable model) | WAIT |

**Confidence decomposition**:

```
overall = data_quality · (0.4 + 0.3·model_agreement + 0.3·portfolio_fit_confidence)
```

`model_agreement` = fraction of computable models whose score's sign matches the
combined score's sign (0-scored models always count as agreeing). This multiplicative
form is deliberate: `overall` is provably monotonic non-decreasing in `data_quality`
holding the other two terms fixed, which is what makes "confidence never rises when
data quality falls" (CLAUDE.md §1/§10) mechanically true rather than merely
tested-in-by-coincidence — see `test_ensemble_confidence_never_rises_when_data_quality_falls`.

**Hard safeguards** (each covered by a dedicated test):

1. **Concentration breach forces AVOID.** If `portfolio_fit.score ≤ -0.8` and the raw
   action would be BUY/BUY_GRADUALLY, the action is overridden to AVOID.
2. **DEMO/stale data forbids new-money actions.** If the underlying quote's freshness is
   DEMO/SIMULATED, or its `source_type` is CACHE, `confidence.overall` is capped at
   `STALE_CONFIDENCE_CAP = 0.5` and a raw BUY/BUY_GRADUALLY is downgraded to HOLD. No
   decision ever recommends new money based on unverified data.
3. **Confidence floor forces WAIT.** If `confidence.overall < CONFIDENCE_FLOOR = 0.25`
   after the above, the action becomes WAIT regardless of the raw score.
4. **Capability gate.** Only `CapabilityStatus.FULL` instruments (equities/ETFs) ever
   reach the ensemble; others are reported as "not analyzed" with a coded reason, never
   silently skipped.
5. **DEMO watermark.** `Decision.is_demo` is set whenever the portfolio is a DEMO
   portfolio *or* the quote/history provenance is DEMO, regardless of the action taken.

### Sizing (`indicative_amount`)

A simple, documented fixed-percentage rule — **not a portfolio optimizer** (out of
scope until v0.2's portfolio builder): available budget is `profile.monthly_contribution`
for BUY_GRADUALLY, or 3× that for a one-off BUY (`BUY_ONE_OFF_CONTRIBUTION_MULTIPLE`).
The suggested amount is `min(budget, room_left)`, where `room_left = max_position_value -
current_position_value` and `max_position_value` uses the same risk-scaled weight cap as
the portfolio-fit model. Missing profile/portfolio-value data → `indicative_amount:
null` with a coded reason; the rest of the decision (action, evidence, confidence) is
still returned — sizing is never a gate on the analysis itself.

### Entry range, horizon, review date, invalidation conditions

- **Entry range** = `current_price ± 0.5 · ATR(14)` when both are available, else
  `null`.
- **Horizon** is a **code** (`six_to_twelve_months`, `immediate_to_one_month`,
  `revisit_in_one_month`), translated client-side via `decisions.horizon_<code>` — never
  raw English prose baked into the backend, so the UI stays fully bilingual
  (CLAUDE.md §8). BUY/BUY_GRADUALLY/HOLD → 6-12 months (review in 90 days);
  REDUCE/SELL → immediate to 1 month (14 days); AVOID/WAIT → revisit in 1 month (30
  days).
- **Invalidation conditions** are two coded, action-appropriate statements (e.g. "price
  closes below its long-term moving average" for a BUY/HOLD; "price recovers above its
  long-term moving average" for a SELL/REDUCE/AVOID).

### Explanations

Every evidence/risk/assumption/invalidation item is `{code, params}` — an i18n key
suffix plus interpolation parameters, translated client-side via
`t(\`decisions.evidence_${code}\`, params)`. This is the same pattern already
established for `ProfileInconsistency` in Phase 2, and keeps the deterministic-core /
UI boundary clean: the backend never generates language-specific prose.

### Persistence

`Decision` + `Decision Evidence` tables (migration `0004_decisions`), append-only like
`Transaction` — each "Analyze my portfolio" run inserts fresh rows; listing surfaces
only the latest non-dismissed, non-snoozed row per position. `inputs_snapshot_json`
records the symbol, current price, ATR, quote provenance, position weight, portfolio
value, and available budget actually used, so a future journal/performance-tracking
phase can replay exactly what informed a given call (CLAUDE.md §9).

## 5. What decisions are (and are not) about

Decisions are generated only for instruments **already held** in the analyzed
portfolio. v0.1 has no watchlist/screener, so there is no candidate universe of
not-yet-held instruments to recommend buying from scratch — BUY/BUY_GRADUALLY mean
"increase this existing holding," not "buy this new thing."
