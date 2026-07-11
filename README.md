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

**Phase 0 — Environment, Repository, and Quality Foundation.** Repository skeleton, tooling,
scripts, and CI only. No application code yet (backend/frontend app code starts in Phase 1).

## Repository layout

```
meridian/
├── apps/
│   ├── backend/        # FastAPI app, domain, quant, providers, db (Phase 1+)
│   └── frontend/       # React PWA (Phase 1+)
├── packages/shared/    # shared types/contracts (e.g., generated OpenAPI types)
├── data/
│   ├── demo/           # committed demo seed data
│   └── local/          # gitignored runtime data (db, caches, uploads)
├── docs/
├── scripts/
├── .env.example
├── .gitignore
├── CLAUDE.md, README.md, LICENSE, CONTRIBUTING.md
```

## Quickstart (placeholder — expands in later phases)

Target machine: MacBook Pro 13" 2019 (Intel i5, 8 GB RAM) or similar. See
[`docs/SETUP_MAC.md`](docs/SETUP_MAC.md) for full setup instructions on that hardware.

```bash
# 1. Verify tooling, create the backend virtualenv, install all dependencies
bash scripts/setup.sh

# 2. Run backend + frontend tests, lint, and type checks
bash scripts/test.sh

# 3. Start local dev servers (backend API is a placeholder until Phase 1)
bash scripts/start.sh

# Stop dev servers
bash scripts/stop.sh

# Back up local runtime data (data/local) to a timestamped folder
bash scripts/backup.sh
```

No real market data, no credentials, and no LLM are required to run Meridian in demo mode.

## License

MIT — see [`LICENSE`](LICENSE).
