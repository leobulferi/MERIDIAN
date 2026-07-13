# Limitations (v0.1, as of Phase 4)

An explicit, honest list of what Meridian v0.1 does **not** do, and the known
simplifications in what it does do — required by CLAUDE.md §1 ("never fabricate,"
never imply more precision or certainty than the system actually has) and referenced
from the Phase 4 acceptance criteria. If something isn't listed here or explained
elsewhere in `docs/`, assume it's a real gap rather than an intentional simplification —
file it.

## Out of scope entirely in v0.1

Interfaces are designed for these (per CLAUDE.md §9), but nothing is built:

- **No live or paper trading, no order execution of any kind.** Decisions are
  recommendations only; nothing is ever bought, sold, or submitted anywhere.
- **No broker integrations or automation.** Scalable Capital (and any broker) appears
  only as a free-text `broker` metadata label on `Account`/`Transaction` — Meridian
  never connects to a broker, scrapes a logged-in page, or stores broker credentials.
  CSV import is the only supported way to bring in real transaction history, via a
  generic column-mapping importer (not a Scalable-Capital-specific parser).
- **No portfolio optimization / portfolio builder.** Position sizing in the decision
  engine is a simple fixed-percentage rule (see `docs/QUANT_MODELS.md` §4), not an
  optimizer.
- **No backtesting, no Monte Carlo, no historical replay.**
- **No LLM, no AI assistant, no agents of any kind.** Every explanation is a
  deterministic, coded template rendered client-side via i18n — no natural-language
  generation anywhere in the request path.
- **No adaptive/ML model weights.** The decision engine's ensemble weights are fixed
  constants in code, never learned or adjusted from outcomes.
- **No watchlists, screeners, news, or scheduler/notifications.** Decisions are
  generated only on demand ("Analyze my portfolio"), and only for instruments **already
  held** in the portfolio being analyzed — there is no candidate universe of not-yet-held
  instruments to screen or recommend from scratch.
- **No asset classes beyond equities/ETFs get a decision.** Bonds/funds are
  `PARTIAL`-capability (valued but not decisioned); crypto/commodities/cash are
  `DATA_ONLY`; everything else is `UNSUPPORTED`. The decision engine only ever reaches
  `CapabilityStatus.FULL` instruments; others surface an honest "not analyzed" entry
  with a coded reason instead of a fabricated decision.
- **No multi-user auth, no cloud deployment.** Single local user, SQLite on one Mac.

## Known simplifications in what v0.1 *does* build

- **No FX conversion.** A portfolio holding value in more than one currency never gets a
  single combined total, XIRR, or risk-metric figure — those are honestly reported as
  `not_computable` with a stated reason, never silently converted or blended.
- **Portfolio-level risk metrics are a static current-weight approximation.** They apply
  *today's* position weights to each position's historical daily returns, not the
  portfolio's actual weights at each historical date (v0.1 doesn't store historical
  weight snapshots). Documented in the risk-metrics section of the UI and in
  `docs/QUANT_MODELS.md`.
- **The goal-projection assumed return (4%/yr) is a single global constant**, not
  adjusted per goal's required risk level or the user's actual portfolio composition —
  deliberately, so the projection can't be mistaken for a data-driven forecast. Always
  labeled "assumption," never "forecast," in the UI.
- **Decision-engine position sizing is a fixed-percentage rule**, not an optimizer or a
  true risk-budgeting model. The weight cap (5%/8%/12%) scales only with the profile's
  coarse `required` `RiskLevel` (LOW/MEDIUM/HIGH), not a continuous risk score.
- **Only one real market-data provider is verified and wired up**: Alpha Vantage, free
  tier, EOD-only, 25 requests/day (see `docs/DATA_PROVIDERS.md`). A first "Analyze my
  portfolio" run on a portfolio with many positions can exhaust that quota; the fallback
  chain (real → cache → DEMO) degrades honestly rather than failing, but confidence is
  capped accordingly (see the DEMO/stale-data safeguard in `docs/QUANT_MODELS.md`).
  Alpha Vantage's `SYMBOL_SEARCH` endpoint is implemented per its documentation but was
  not live-tested (to avoid spending shared quota) — see `docs/DATA_PROVIDERS.md` for
  exactly what was and wasn't verified.
- **History windows are capped at 252 trading days** (~1 year) for both analysis and
  decisions, per CLAUDE.md §3's Low Resource Mode / bounded-data-window requirement on
  the 2019 MacBook target — longer-horizon patterns (e.g. multi-year trend) are not
  considered.
- **The decision engine's five models are deliberately simple**, not the full 21-family
  spec referenced in the original master prompt: trend (SMA regime), momentum
  (risk-adjusted return), volatility state, portfolio fit, and data confidence. This is
  an explicit Phase 4 scope decision (see the Phase 4 report in
  `docs/IMPLEMENTATION_PLAN.md`), designed to be extended, not a placeholder.
- **Transactions cannot be edited or deleted once recorded** (append-only ledger,
  Phase 2) — a correction requires a new offsetting transaction.
- **The 29-point "Definition of Done" and full 47-section master spec** this project
  originally referenced were intentionally replaced by the phased roadmap in
  `docs/ROADMAP.md` (see its "Guiding change from the original spec" section) — v0.1
  covers Phases 0-4 only; the items in "Out of scope entirely" above are exactly the
  master-spec capabilities deferred to v0.2+.

## Honest degradation

Per CLAUDE.md §1 (principle 10), all of the above degrade honestly rather than
silently: with no credentials and no internet, the app still runs fully on DEMO data
(always visibly labeled DEMO, including on every decision generated from it); with a
real provider configured but rate-limited or unreachable, cached data is used with its
own visible staleness label; nothing ever falls back to a fabricated number.
