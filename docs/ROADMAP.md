# Meridian — Revised Roadmap

## Guiding change from the original spec

The original master prompt asked for the entire system (47 sections, 29 done-criteria) in one run. This roadmap replaces that with **milestones of shippable software**. Each phase ends with a working, tested, committed application. A phase may not begin until the previous phase's acceptance criteria pass.

---

## Milestone v0.1 — "Honest Analyst" (Phases 0–4) — **complete**, tagged `v0.1`

A local PWA where the user completes onboarding, enters or imports a real portfolio, sees professional-grade portfolio analysis with full data provenance, and receives simple, explained, deterministic decisions — in Italian and English, on Mac and iPhone.

| Phase | Name                     | Delivers                                                                                                                               | Ends with                         |
| ----- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| 0     | Environment & foundation | Repo, Git, tooling, CI, scripts, plan docs                                                                                             | `phase-0-complete` tag            |
| 1     | Walking skeleton         | FastAPI + React PWA + SQLite/Alembic + i18n + dark design system + health/diagnostics + demo-mode flag                                 | `phase-1-complete`                |
| 2     | Core domain              | Onboarding & financial profile, portfolios, positions, transactions, manual entry, CSV import, dashboard                               | `phase-2-complete`                |
| 3     | Data platform            | Provider abstraction, ≥1 verified real data source (with demo fallback), cache, provenance, freshness, quotas                          | `phase-3-complete`                |
| 4     | Quant & decisions        | Returns/indicators/risk metrics, portfolio analysis, deterministic decision engine, bilingual beginner explanations, decision cards UI | `phase-4-complete` = **v0.1** tag |

**Explicitly excluded from v0.1** (interfaces designed, features not built): live/paper order execution, broker integrations, portfolio optimization/builder, backtesting, Monte Carlo, LLM assistant and agents, adaptive model weights, watchlists/screeners, news, scheduler/notifications, ML models, asset classes beyond equities/ETFs (others are data-only or unsupported, labeled as such).

---

## Milestone v0.2 — "Simulator" (indicative)

- Paper trading: virtual cash, market/limit/stop orders, fees/spread/slippage approximation, positions, realized/unrealized P&L.
- Prepared orders + independent risk-policy engine (execution level B: prepare → user confirms → paper fill).
- Journal: every decision, order, and outcome recorded and reviewable.
- First backtest (single strategy, no look-ahead, costs included) and goal-oriented Monte Carlo.
- Portfolio builder v1: strategic allocation + 1–2 optimization methods with constraints and a transition plan.

## Milestone v0.3 — "Assistant" (indicative)

- LLM provider abstraction (Anthropic/OpenAI-compatible, local endpoint, strict no-LLM mode), backend-only keys, budgets, Setup Center.
- AI assistant with whitelisted tool registry, Pydantic-validated outputs, full audit logging.
- Deterministic agent orchestration (Data/Technical/Risk/Portfolio/Supervisor) with bounded loops.
- Watchlists, screeners, scheduler, notifications.

## Milestone v0.4+ — "Platform" (indicative)

- Model-performance tracking, bounded adaptive weights with rollback.
- Historical replay, stress scenarios, "What if I followed Meridian?".
- Additional asset classes with per-class capability status; news/events.
- Broker adapter interface hardening; authentication abstraction; optional cloud deployment; multi-user readiness.

---

## Phase gating rule

Before starting phase N: checkout latest, run `scripts/test.sh` + lint + type check + build. If the phase N−1 acceptance criteria fail, repair before any new work. Every phase closes with a factual report in `docs/IMPLEMENTATION_PLAN.md` and a tagged commit.
