# PHASE 3 — Data Platform: Provider Abstraction, One Verified Source, Provenance, Freshness

Read `CLAUDE.md`. Gate: `bash scripts/test.sh` passes and tag `phase-2-complete` exists. Otherwise repair first.

## Objective

A provider-agnostic market-data layer with at least one **verified** real data source, a deterministic demo provider, caching, quota awareness, and mandatory provenance/freshness on every data point — surfaced in the UI.

## Scope

### Provider abstraction

1. Define Python interfaces (Protocol/ABC) for the v0.1 capability set: instrument search, instrument metadata, latest quote, historical daily OHLCV. (Declare — but do not implement — interface slots for intraday, fundamentals, dividends, news, macro; mark them `NotImplemented` per provider in the capability matrix.)
2. Provider registry + capability matrix + fallback chain + per-provider health status + rate-limit/quota tracker + request deduplication + SQLite-backed cache (`MarketDataPoint` table with full provenance columns; new Alembic migration, plus `ProviderConfiguration`, `ProviderHealth`).
3. **Provenance is mandatory** on every response object: provider, source type, symbol, market timestamp, retrieval timestamp, freshness category (REALTIME / DELAYED / EOD / CACHED / DEMO / SIMULATED), known delay, quality score, error status. No code path may return price data without it.

### Providers

4. **DemoProvider**: deterministic, seeded from committed fixtures in `data/demo/market/` (a small universe of ~10 liquid equities/ETFs with ≥3 years of plausible daily OHLCV). Always available; everything it returns is flagged DEMO.
5. **One real provider — verification protocol (mandatory before writing the adapter):**
   1. Fetch and read the provider's **current official documentation** (candidates to evaluate, in order of preference for free/no-or-easy-key EOD data suitable for personal use: Stooq CSV endpoints, Alpha Vantage free tier, Twelve Data free tier, EODHD free tier; also verify whether Frankfurter/ECB is appropriate for FX rates as a secondary source).
   2. Record in `docs/DATA_PROVIDERS.md`: auth requirements, rate limits, supported markets/assets, delay, personal-use terms, cost, restrictions — with links.
   3. Implement only what the docs support; no undocumented endpoints; no scraping prohibited/fragile sites.
   4. Live-test the adapter with real calls during this session and record actual results. **If internet/keys are unavailable, implement the adapter, mark it `UNVERIFIED — pending live test` in code, docs, and Setup Center, and do not claim it works.**
6. If the chosen provider needs an API key: add to `.env.example`, add a Setup Center section (Settings) with key entry (backend-stored), connection test button, quota display, and clear instructions. The app must remain fully functional without the key (demo fallback).

### Behavior

7. Fallback chain: configured real provider → cache (marked CACHED with age) → demo (marked DEMO). Never silently substitute: the freshness badge always tells the truth.
8. Respect Low Resource Mode: on-demand fetching only (no scheduler yet), bounded concurrency, batch/deduplicate symbol requests, small default history windows.
9. Backend endpoints: `/api/v1/instruments/search`, `/api/v1/instruments/{id}`, `/api/v1/market-data/quote`, `/api/v1/market-data/history`, `/api/v1/providers` (status/health/config).

### UI

10. Markets section v1: instrument search; instrument page with metadata, latest quote, daily price chart (downsampled server-side for long ranges), and a **provenance panel** (provider, freshness badge, delay, retrieved-at, quality) — bilingual, mobile-friendly.
11. Portfolio & dashboard upgrade: positions valued with latest available prices; current value / unrealized P&L now real, each valuation showing its freshness badge; instruments without data show "no market data" honestly (never a fake price).
12. Settings → Providers: health, quotas, cache stats, clear-cache action; Setup Center entries per §6.

## Out of scope

Scheduler/polling, watchlists, news, fundamentals, intraday, quant metrics, decisions.

## Tests

- Interface contract tests run against DemoProvider (and mocked real provider): every response carries complete provenance; freshness categorization correct for fresh/stale/cached/demo cases.
- Fallback chain: real fails → cache; cache empty → demo; labels correct at each step.
- Cache: hit/miss, staleness expiry, dedup of concurrent identical requests.
- Quota tracker decrement + blocking at limit (mocked).
- Real adapter: unit tests with recorded/mocked responses; live smoke test executed manually this session (results recorded, not asserted in CI).
- Frontend: provenance panel rendering; portfolio valuation states (priced / stale / no data).

## Acceptance criteria

- [ ] With no credentials and no network: full app works on demo data, everything labeled DEMO.
- [ ] With the verified provider: real quotes/history flow to Markets and portfolio valuation, with truthful freshness labels (record a real example in the phase report).
- [ ] `docs/DATA_PROVIDERS.md` complete and honest (verified vs UNVERIFIED explicit).
- [ ] No data ever displayed without provenance.
- [ ] `scripts/test.sh` passes; build succeeds; migrations apply; `git status` clean (no cached data committed).

## Checkpoint

Tag `phase-3-complete`. Append factual Phase 3 report (including live-test evidence or UNVERIFIED status) to `docs/IMPLEMENTATION_PLAN.md`. Stop. Do not begin Phase 4.
