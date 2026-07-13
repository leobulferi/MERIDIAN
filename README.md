# Meridian

Meridian is a **local-first, bilingual (Italian/English), installable PWA** that acts as a
personal investment decision engine for a single beginner-to-intermediate investor.

It is not a passive dashboard. Its core loop is:

> collect data → analyze instruments and the user's portfolio → produce explicit,
> explained, risk-checked decisions (BUY / BUY_GRADUALLY / HOLD / REDUCE / SELL / AVOID / WAIT)
> → let the user simulate them via paper trading → record everything → learn conservatively
> over time.

Every primary surface answers: _What should I do? Why? How much? At what price? Over what
horizon? What could make this wrong? How confident is the system? What data was used, and
how fresh is it?_

Full product rules, architecture, and non-negotiable principles live in [`CLAUDE.md`](../CLAUDE.md).

## v0.1 scope — "Honest Analyst" (Phases 0–4)

A local PWA where the user completes onboarding, enters or imports a real portfolio, sees
professional-grade portfolio analysis with full data provenance, and receives simple,
explained, deterministic decisions — in Italian and English, on Mac and iPhone.

Explicitly **out of scope for v0.1**: live/paper order execution, broker integrations,
portfolio optimization/builder, backtesting, Monte Carlo, LLM assistant and agents, adaptive
model weights, watchlists/screeners, news, scheduler/notifications, ML models, asset classes
beyond equities/ETFs.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the full phase breakdown and
[`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) for the running phase log.

## Status

**v0.1 complete (Phases 0-4).** Onboarding and financial profile, portfolios/positions/
transactions with manual entry and CSV import, a provider-backed market-data layer with
full provenance and a DEMO fallback, a quant library (returns, indicators, risk
metrics), portfolio analysis (performance, risk, concentration, correlation, distance
from goals), and a deterministic, explained decision engine (BUY / BUY_GRADUALLY / HOLD
/ REDUCE / SELL / AVOID / WAIT) with a three-level (In brief / Why / Full analysis) UI —
in Italian and English, on Mac and iPhone. See `docs/DELIVERY_REPORT.md` for the full
v0.1 delivery summary, `docs/ARCHITECTURE.md` for the current technical snapshot, and
`docs/IMPLEMENTATION_PLAN.md` for the phase-by-phase log. User-facing walkthroughs:
`docs/USER_GUIDE_EN.md` / `docs/USER_GUIDE_IT.md`. Known gaps and simplifications:
`docs/LIMITATIONS.md`.

## Repository layout

```
meridian/
├── apps/
│   ├── backend/        # FastAPI app, domain, quant, providers, db
│   └── frontend/       # React PWA
├── packages/shared/    # shared types/contracts (hand-written in Phase 1; see its README)
├── data/
│   ├── demo/           # committed demo seed data
│   └── local/          # gitignored runtime data (db, caches, uploads)
├── docs/
├── scripts/
├── .env.example
├── .gitignore
├── CLAUDE.md, README.md, LICENSE, CONTRIBUTING.md
```

## Quickstart

Target machine: MacBook Pro 13" 2019 (Intel i5, 8 GB RAM) or similar (also runs fine on
Windows via Git Bash). See [`docs/SETUP_MAC.md`](docs/SETUP_MAC.md) for full setup
instructions on that hardware.

```bash
# 1. Verify tooling, create the backend virtualenv, install all dependencies
bash scripts/setup.sh

# 2. Run backend + frontend tests, lint, and type checks
bash scripts/test.sh

# 3. Apply database migrations and start local dev servers
bash scripts/start.sh
# → prints http://127.0.0.1:8000 (backend), http://127.0.0.1:5173 (frontend),
#   and LAN URLs for iPhone access (see docs/IPHONE_ACCESS.md)

# Stop dev servers
bash scripts/stop.sh

# Back up local runtime data (data/local) to a timestamped folder
bash scripts/backup.sh
```

No real market data, no credentials, and no LLM are required to run Meridian in demo mode.

## License

MIT — see [`LICENSE`](LICENSE).
