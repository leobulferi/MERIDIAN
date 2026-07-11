# PHASE 4 — Quantitative Engine, Portfolio Analysis, Deterministic Decisions (v0.1 Completion)

Read `CLAUDE.md`. Gate: `bash scripts/test.sh` passes and tag `phase-3-complete` exists. Otherwise repair first.

## Objective

Real quantitative analysis of instruments and the user's portfolio, plus a **simple, transparent, deterministic decision engine** producing structured, risk-aware, beginner-explained recommendations in Italian and English. This completes v0.1.

## Scope

### Quant library (`apps/backend/.../quant/` — pure, typed, no I/O)

1. Returns: simple, log, cumulative, annualized; benchmark-relative where a benchmark series exists.
2. Indicators (daily data): SMA, EMA, momentum/rate-of-change, RSI, MACD, ATR, Bollinger Bands, realized and downside volatility, drawdown series, max drawdown, volume trend.
3. Risk/portfolio metrics: portfolio volatility, Sharpe, Sortino, Calmar, historical VaR and Expected Shortfall (clearly labeled as historical estimates), correlation matrix, concentration (top-N weight, HHI), currency/asset-class/sector exposure where data exists.
4. **Missing-input rule (hard):** every function validates inputs (length, NaNs, minimum sample size) and returns a typed `NotComputable(reason, missing)` result instead of a number. Never fabricate.
5. Known-value tests from hand-computed fixtures for every metric, plus property tests (e.g., weights sum to 1; max drawdown ≤ 0; VaR ≤ 0 for loss convention chosen — document conventions in `docs/QUANT_MODELS.md`).

### Portfolio analysis service

6. For each user portfolio: performance since inception (money-weighted approximation from transactions; label the method), current allocation, concentration, correlation clusters (simple threshold grouping), risk metrics from §3, distance from goals (deterministic projection at profile contribution rate under stated assumptions — displayed as an assumption-labeled estimate, not a forecast), and per-position diagnostics.
7. Every analysis result carries the aggregate **data quality** of its inputs (derived from provenance) and lists which metrics were NotComputable and why.

### Deterministic decision engine (v0.1 — intentionally simple, honest, extensible)

8. Implement 3–5 transparent model modules only (this is not the full 21-family spec): (a) trend (price vs SMA regime), (b) momentum (risk-adjusted 6–12m), (c) volatility state, (d) portfolio fit (concentration/exposure impact), (e) data confidence. Each returns the typed result from the spec: score, direction, confidence, evidence, risks, data requirements, missing data, horizon, model version.
9. Rule-based ensemble (documented weights in code + `docs/QUANT_MODELS.md`; no ML, no adaptation) producing the full **Decision schema** (Pydantic, compatible with the master spec's §17 JSON): action ∈ {BUY, BUY_GRADUALLY, HOLD, REDUCE, SELL, AVOID, WAIT}, target/current weight, indicative amount from profile risk budget via simple documented sizing rules, entry range, horizon, review date, invalidation conditions, decomposed confidence (overall, data quality, model agreement, portfolio fit), supporting + contrary evidence, major risks, freshness, assumptions.
10. Hard safeguards (tested invariants): confidence never rises when data quality falls; stale/DEMO data caps confidence and forces conservative actions (HOLD/WAIT bias) with the limitation stated; no decision for instruments outside supported capability (equities/ETFs FULL; others → honest "analysis not supported for this asset class yet"); decisions on DEMO data are watermarked DEMO.
11. Persist decisions (`Decision`, `DecisionEvidence` tables; migration) with inputs snapshot/reference for future journal and performance tracking. Decisions are **recommendations only** — no orders, no execution anywhere in v0.1.

### Explanations (deterministic templates, IT + EN)

12. Three-level presentation per decision: _In brief_ (action card like spec §9 example: action, amount, plan, horizon, confidence word, freshness), _Why_ (2–4 plain-language evidence sentences from templates filled with real values), _Full analysis_ (all model outputs, metrics, contrary evidence, risks, invalidation conditions, assumptions). No opaque scores without decomposition.
13. Glossary v1 (`GlossaryEntry` seed, IT+EN) for every term the UI uses this phase (return, volatility, drawdown, Sharpe, Sortino, RSI, MACD, ATR, VaR, Expected Shortfall, diversification, correlation, concentration, momentum, moving average…), each with beginner definition, why it matters, limitation, simple example, formula where useful; wired to tooltips. Learn section lists the glossary.

### UI

14. **Decisions** section: ranked decision cards (instrument, action, strength, confidence, data-quality badge, horizon, amount, principal reason, major risk; expandable full analysis; dismiss/snooze stored locally in DB). Generated on demand via an "Analyze my portfolio" action (no scheduler in v0.1).
15. **Portfolio** analysis tab: metrics, allocation and drawdown/performance charts (server-downsampled), concentration and exposure views, NotComputable items shown honestly with reasons.
16. Home v2: high-priority decisions, urgent risk flags (e.g., concentration breach), goal progress, freshness summary.

### Delivery (v0.1 close-out)

17. Update all docs to match reality: `README.md` quickstart, `docs/ARCHITECTURE.md`, `docs/QUANT_MODELS.md`, `docs/LIMITATIONS.md` (explicit v0.1 boundaries incl. Scalable Capital status), `docs/ROADMAP.md` (from kit), `docs/USER_GUIDE_IT.md`, `docs/USER_GUIDE_EN.md`, `docs/TROUBLESHOOTING.md`.
18. Create `DELIVERY_REPORT.md` per master spec §44: what was built, working vs demo-only, real integrations vs UNVERIFIED, actual test/lint/type/build results (really run), setup/start commands, local + iPhone URLs, GitHub connection steps, known limitations, next recommended upgrade (v0.2 paper trading), key files to edit.

## Out of scope

Orders, paper trading, backtesting, Monte Carlo, optimization/portfolio builder, LLM anything, agents, watchlists, news, scheduler, notifications, ML, adaptive weights.

## Tests

Known-value + property tests for all quant functions; NotComputable paths; ensemble determinism (same inputs → same decision); confidence/data-quality invariant; stale-data conservatism; unsupported-asset-class refusal; decision persistence; explanation templates render valid IT and EN with no missing interpolations; API tests for analysis + decisions endpoints; frontend tests for decision card states and portfolio analysis states.

## Acceptance criteria

- [ ] End-to-end on real entered portfolio + verified provider data: analysis correct (hand-verify one metric set in the report), decisions generated with full three-level bilingual explanations and truthful freshness/confidence.
- [ ] Same flow works credential-free on DEMO data, watermarked DEMO throughout.
- [ ] All invariants above pass as automated tests.
- [ ] All 29-point master "Definition of Done" items **that fall within v0.1 scope** pass; excluded items are listed in `docs/LIMITATIONS.md`.
- [ ] `scripts/test.sh`, lint, type checks, production build all pass; UI verified at iPhone width; `git status` clean.
- [ ] `DELIVERY_REPORT.md` complete and factual.

## Checkpoint

Tag `phase-4-complete` and `v0.1`. Append Phase 4 report to `docs/IMPLEMENTATION_PLAN.md`. Respond with the concise factual summary format of master spec §47 (adapted to v0.1 scope). Stop.
