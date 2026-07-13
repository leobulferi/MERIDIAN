# Meridian v0.1 — Delivery Report

**Milestone:** v0.1 "Honest Analyst" (Phases 0-4) — complete.
**Date:** 2026-07-13.
**Tags:** `phase-0-complete` through `phase-4-complete`, `v0.1`.

This report follows the master spec's §44 delivery-report format, adapted to the
phased-roadmap scope actually built (see `docs/ROADMAP.md` — the original 47-section /
29-point master prompt was intentionally replaced by five shippable phases; v0.1 covers
Phases 0-4 only).

## 1. What was built

- **Phase 0-1**: repo/tooling/CI foundation; FastAPI + SQLite/Alembic backend; an
  installable, dark-themed, bilingual (IT/EN) React PWA; health/diagnostics; DEMO mode.
- **Phase 2**: onboarding wizard + financial profile (willingness/ability/required risk
  classification, inconsistency findings), portfolios/accounts/positions, an append-only
  transaction ledger (BUY/SELL/DIVIDEND/FEE/DEPOSIT/WITHDRAWAL) with oversell/negative-
  cash invariants, CSV import (template → mapping → dry-run preview → commit), and a
  dashboard.
- **Phase 3**: a provider-abstraction layer (`MarketDataProvider` Protocol), a DEMO
  provider (committed fixtures, always available), one verified real provider (Alpha
  Vantage, free tier — see `docs/DATA_PROVIDERS.md`), a fallback chain (real → cache →
  DEMO) with mandatory `Provenance` on every response, quota tracking, a Markets UI
  section, and real market valuation on positions/dashboard.
- **Phase 4** (this session): a pure quant library (returns, indicators, risk metrics —
  `apps/backend/src/meridian_backend/quant/`), a portfolio analysis service (money-
  weighted XIRR, risk metrics, concentration, correlation clusters, distance from
  goals), a deterministic five-model decision engine with a documented rule-based
  ensemble and hard safeguards (`apps/backend/src/meridian_backend/decisions/`),
  persisted `Decision`/`DecisionEvidence` records, a 22-term bilingual glossary, and the
  corresponding UI: Decisions and Portfolio Analysis sections, a Home v2 summary (top
  decisions, risk flags, freshness), and a real Learn/Glossary page. Full detail in
  `docs/QUANT_MODELS.md`.

## 2. Working vs. demo-only

| Area | Status |
|---|---|
| Onboarding, portfolios, transactions, CSV import | Fully working with real user data |
| Market data (Alpha Vantage) | Real when a free API key is configured in Settings → Providers; **DEMO fallback always available and clearly labeled** with no key/quota/network |
| Portfolio valuation, analysis, decisions | Fully computed from whatever price data is actually available (real or DEMO) — never fabricated; DEMO-sourced decisions are watermarked and restricted to conservative actions (see §10 safeguard in `docs/QUANT_MODELS.md`) |
| Paper trading, order execution, broker automation | **Not built** (v0.2+, see `docs/LIMITATIONS.md`) |
| LLM / AI assistant | **Not built** (v0.3+) |

## 3. Real integrations vs. UNVERIFIED

- **Alpha Vantage** `GLOBAL_QUOTE` and `TIME_SERIES_DAILY_ADJUSTED` — **live-verified**
  this project (Phase 3), real request/response captured in `docs/DATA_PROVIDERS.md`.
- **Alpha Vantage** `SYMBOL_SEARCH` — implemented per public documentation, **not
  live-tested** (avoided spending the shared 25/day quota during development). Marked
  UNVERIFIED in `docs/DATA_PROVIDERS.md`.
- **Stooq** — evaluated and **rejected**: its CSV endpoint now serves a JS
  proof-of-work bot challenge; solving it would circumvent anti-bot protection
  (against CLAUDE.md §6). Documented, not implemented.
- **Frankfurter** (ECB FX rates) — verified reachable, **deliberately not implemented**
  this phase; multi-currency portfolios show honest per-currency breakdowns with a
  `null` combined total rather than a fabricated FX conversion.
- No other external integrations exist in v0.1.

## 4. Tests / lint / type checks / build — actually run this session

```
Backend:  ruff check       → All checks passed! (103 source files)
Backend:  mypy --strict    → Success: no issues found in 103 source files
Backend:  pytest           → 154 passed (81 pre-Phase-4 + 73 new: 38 quant, 19 decision
                              model/ensemble, 7 analysis-endpoint, 8 decisions-endpoint,
                              1 glossary-endpoint)
Frontend: eslint           → clean
Frontend: prettier --check → all files match style
Frontend: tsc --noEmit     → clean
Frontend: vitest           → 42 passed (33 pre-Phase-4 + 9 new: DecisionsSection,
                              PortfolioAnalysisSection, LearnPage)
Frontend: vite build       → succeeds (production bundle, PWA service worker generated)
Migrations: alembic upgrade head from empty AND from each prior phase's baseline
            (0001→0002→0003→0004) — verified up/down/up, no data loss
```

Full command: `bash scripts/test.sh` from the repo root — exits 0.

**Browser verification (this session, Playwright, both headless-verified and visually
inspected via screenshots):** desktop (1280×900) and iPhone width (390×844), zero
console/page errors across: Home, Portfolio detail (positions, Decisions section
including a real "Analyze my portfolio" run against the DEMO portfolio, Portfolio
Analysis section, transactions, CSV import), Learn/Glossary (expand/collapse), Settings.
One real Italian-translation bug (`decision.horizon` was raw English prose) was found
via this visual pass and fixed (horizon is now a code translated via
`decisions.horizon_<code>`, matching the rest of the app's i18n-key pattern) — see the
Phase 4 report in `docs/IMPLEMENTATION_PLAN.md` for detail.

## 5. Setup / start commands

```bash
bash scripts/setup.sh   # first time only: backend venv + all deps, frontend npm install
bash scripts/test.sh    # backend+frontend lint, type-check, tests
bash scripts/start.sh   # applies migrations, starts backend (8000) + frontend (5173)
bash scripts/stop.sh    # stops both
bash scripts/backup.sh  # snapshots data/local/meridian.db
bash scripts/reset_demo.sh   # resets the DEMO portfolio to its committed seed
```

## 6. Local + iPhone URLs

- Local: `http://127.0.0.1:8000` (backend), `http://127.0.0.1:5173` (frontend).
- LAN/iPhone: printed by `scripts/start.sh` at runtime (varies by network — this
  session's Mac showed `http://192.168.178.125:5173`); requires the Mac backend running
  and both devices on the same Wi-Fi. See `docs/IPHONE_ACCESS.md`. There is no cloud
  component — monitoring stops when the Mac process stops (`docs/LIMITATIONS.md`).

## 7. GitHub connection

The repository is already connected to `origin` = `https://github.com/leobulferi/MERIDIAN.git`,
and was in sync with `origin/main` at the start of this session. This session's Phase 4
commits and the `phase-4-complete`/`v0.1` tags are **local only** — per CLAUDE.md §5,
nothing is pushed without your explicit go-ahead. Push when ready:

```bash
git push origin main
git push origin --tags
```

## 8. Known limitations

Full explicit list in `docs/LIMITATIONS.md`. Headline items: no live/paper trading, no
broker automation, no portfolio optimizer, no backtesting/Monte Carlo, no LLM/agents, no
watchlists/screeners/news/scheduler, decisions cover equities/ETFs only and only
instruments already held (no screener), portfolio risk metrics use a static
current-weight approximation, the goal-projection assumed return (4%/yr) is a fixed
global constant, and only one real market-data provider (Alpha Vantage, EOD, 25
req/day) is wired up.

## 9. Next recommended upgrade

**v0.2 "Simulator"** (see `docs/ROADMAP.md`): paper trading (virtual cash, market/limit/
stop orders with fee/spread/slippage approximation), an independent risk-policy engine
gating prepared orders (execution level B: prepare → user confirms → paper fill), a
journal recording every decision/order/outcome, a first no-look-ahead backtest, and
portfolio-builder v1 (1-2 optimization methods with constraints). The Phase 4 decision
schema (`Decision`/`DecisionEvidence`, `inputs_snapshot_json`) was deliberately built
extensible toward this — see CLAUDE.md §9's v0.1-toward-later-milestones obligations.

## 10. Key files to edit

| To change... | Edit |
|---|---|
| Quant formulas/conventions | `apps/backend/src/meridian_backend/quant/` (+ `docs/QUANT_MODELS.md`) |
| Decision model logic | `apps/backend/src/meridian_backend/decisions/models.py` |
| Ensemble weights/thresholds/safeguards | `apps/backend/src/meridian_backend/decisions/ensemble.py` |
| What data feeds a decision | `apps/backend/src/meridian_backend/domain/services/decision_engine.py` |
| Portfolio analysis metrics | `apps/backend/src/meridian_backend/domain/services/analysis_service.py` |
| Decision/analysis UI | `apps/frontend/src/pages/portfolio/DecisionsSection.tsx`, `PortfolioAnalysisSection.tsx` |
| Glossary content | `apps/backend/src/meridian_backend/glossary.py` (terms) + `apps/frontend/src/i18n/locales/{en,it}/common.json` (`glossary.*`, text) |
| Bilingual strings generally | `apps/frontend/src/i18n/locales/{en,it}/common.json` |
| API/domain schemas | `apps/backend/src/meridian_backend/domain/schemas/` ↔ `packages/shared/src/types.ts` (hand-mirrored, not codegen) |
| DB schema | `apps/backend/src/meridian_backend/domain/models/` + a new Alembic migration in `apps/backend/alembic/versions/` |
