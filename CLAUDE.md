# CLAUDE.md — Meridian Project Constitution

This file governs all Claude Code sessions in this repository. It applies to every phase. Phase prompts define _what_ to build; this file defines _how_ and _what is never acceptable_.

---

## 1. Product vision

Meridian is a **local-first, bilingual (IT/EN), installable PWA** that acts as a personal investment decision engine for a single beginner-to-intermediate investor.

It is not a passive dashboard. Its core loop is:

> collect data → analyze instruments and the user's portfolio → produce explicit, explained, risk-checked decisions (BUY / BUY_GRADUALLY / HOLD / REDUCE / SELL / AVOID / WAIT) → let the user simulate them via paper trading → record everything → learn conservatively over time.

Every primary surface must answer: _What should I do? Why? How much? At what price? Over what horizon? What could make this wrong? How confident is the system? What data was used, and how fresh is it?_

**v0.1 scope (current milestone):** Phases 0–4 only — foundation, core domain, data platform, quantitative analysis, and a simple deterministic decision engine. No live trading, no multi-agent LLM loops, no adaptive learning, no broker execution, no full backtesting. Design clean interfaces so these can be added later without rework.

---

## 2. Non-negotiable principles

1. **Never fabricate.** Never invent APIs, endpoints, provider capabilities, rate limits, prices, test results, or legal permissions. If unverified, mark it `UNVERIFIED` in code comments and docs, and do not represent it as working.
2. **Never claim a test passed unless it was actually run in this session.** Delivery notes must show real command output summaries. If something failed, state what failed, why, what still works, and the next concrete action.
3. **No placeholder screens in delivered scope.** A phase is not done if any in-scope screen is a stub. Out-of-scope features may appear as clearly labeled "Coming later" entries, never as fake-working UI.
4. **No misleading financial output.** Never promise or imply profits. Every displayed number must be traceable to its source. The UI must always distinguish: observed facts, calculated metrics, statistical estimates, forecasts, model outputs, LLM interpretations, assumptions, missing data, and demo/simulated data. Demo data is always visibly labeled **DEMO**.
5. **Provenance is mandatory.** Every market-data response carries: provider, source type, symbol, market timestamp, retrieval timestamp, freshness category (REALTIME / DELAYED / EOD / CACHED / DEMO / SIMULATED), known delay, quality score, and error status. Confidence must decrease when data quality decreases — never the reverse.
6. **Do not compute metrics with missing inputs.** Return a typed "not computable: missing X" result instead of a fake number.
7. **Deterministic core.** All financial calculations and decision logic live in deterministic, tested Python. LLMs (future phases) may only interpret and explain; they never produce prices, balances, metrics, or execute anything. Critical calculations never live inside prompts.
8. **Risk policy is independent.** The risk-policy layer (future full version) validates every prepared order and cannot be bypassed by any model, agent, or LLM. Design interfaces with this in mind from Phase 4.
9. **User confirmation for anything resembling execution.** v0.1 has no execution at all; the decision engine only produces recommendations with explanations.
10. **Honest degradation.** The app must remain useful with no credentials, no internet, and no LLM: demo mode, cached data with visible staleness, deterministic explanation templates.

---

## 3. Target hardware and performance constraints

Target machine: MacBook Pro 13" 2019, Intel i5 quad-core 1.4 GHz, 8 GB RAM, macOS. Primary devices: this Mac + iPhone (Safari) on the same LAN.

Therefore:

- No Docker, Kubernetes, Redis, local LLMs, GPU dependencies, or heavy always-on services.
- **Low Resource Mode on by default:** reduced polling, bounded concurrency, small data windows, downsampled charts, no expensive background work.
- Backend does the computation; the browser never loads full price histories. Paginate tables, lazy-load heavy screens, cache calculations.
- If a preferred dependency installs poorly on Intel macOS, use a lighter stable alternative behind the same interface and document why.

Document clearly: monitoring works only while the Mac backend runs; iPhone access requires the Mac server; 24/7 monitoring requires future cloud deployment.

---

## 4. Architecture and technology

**Frontend:** React + TypeScript + Vite, responsive PWA (manifest + icons + installable), Tailwind CSS, TanStack Query, i18n (react-i18next or equivalent), one lightweight chart library. Dark theme by default.

**Backend:** Python 3.11+ • FastAPI • Pydantic v2 • SQLModel or SQLAlchemy • Alembic migrations • APScheduler (later phases) • structured logging (e.g., structlog).

**Database:** SQLite at `data/local/meridian.db` (never committed), via a repository abstraction compatible with PostgreSQL later. All schema changes go through Alembic.

**Quant stack:** pandas, numpy, scipy, statsmodels, scikit-learn (later). Use scipy optimization behind a clean interface; add cvxpy only if it installs reliably on the target Mac.

**API:** versioned under `/api/v1/...`, typed schemas, standardized error envelope, OpenAPI, pagination, validation.

**Repository layout:**

```
meridian/
├── apps/
│   ├── backend/        # FastAPI app, domain, quant, providers, db
│   └── frontend/       # React PWA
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

**Separation rules:** domain models ≠ HTTP routes; financial calculations ≠ UI; provider adapters ≠ business logic; (future) LLM orchestration ≠ deterministic decisions; (future) execution ≠ recommendation.

---

## 5. Repository, Git, and GitHub rules

- Git initialized; small, meaningful commits with clear messages; never rewrite history unnecessarily.
- Each phase ends with a **tagged commit checkpoint**: `phase-0-complete`, `phase-1-complete`, etc.
- **Never** create or push a remote repository without explicit user authorization and credentials. `docs/GITHUB_SETUP.md` documents the manual `git remote add … && git push` steps.
- GitHub Actions: backend lint (Ruff) + type check (mypy) + tests (pytest); frontend lint (ESLint) + type check (tsc) + tests (Vitest) + production build.
- Never commit: `.env`, secrets, API keys, local databases, uploaded statements, caches, personal financial data. `.gitignore` enforces this; `git status` must be clean and secrets-free at every checkpoint.

---

## 6. Security and privacy

- Backend-only secrets via environment variables; `.env.example` lists every variable with comments. Keys never reach the frontend.
- Input validation everywhere (Pydantic on backend, form validation on frontend).
- Uploads (CSV): size limits, MIME/extension validation, path-traversal protection, parse in a safe temp location.
- Restricted CORS (localhost + LAN origin only).
- Audit log table for significant actions from Phase 2 onward.
- Data export and local-data deletion supported (v0.1: at minimum a documented backup script).
- No telemetry. No broker credentials ever. Never scrape private/logged-in pages. Scalable Capital appears only as broker _metadata_ + generic CSV mapping; no automation without a verified official API.

---

## 7. Coding and testing standards

- Python: Ruff + mypy clean (documented, minimal exceptions allowed); type hints on public functions; Pydantic schemas for all API I/O.
- TypeScript: strict mode; ESLint + Prettier clean.
- Tests: pytest for backend units and API integration; Vitest + React Testing Library for frontend logic/components. Financial calculations require known-value tests (hand-computed fixtures) and invariant tests (e.g., weights sum to 1, confidence cannot rise when data quality falls, metrics with missing inputs return "not computable").
- Every phase's acceptance criteria include: tests pass, lint passes, type checks pass, app starts, production build succeeds.
- Documentation must match actual code. Update docs in the same phase as the code they describe.
- No giant monolithic files. No business logic inside React components beyond view logic.

---

## 8. UX principles

- **Beginner-first, progressive disclosure.** Three levels for every decision: _In brief_ → _Why_ → _Full analysis_. Show the action first, never only opaque scores.
- Every advanced term gets a tooltip/glossary entry: beginner definition, why it matters, limitations, simple example, formula where useful (Italian and English).
- **Bilingual:** Italian default, English complete. All strings via translation keys; locale-aware numbers, currencies, dates, percentages.
- **Dark theme by default.** Apple-like clarity, Scalable-like simplicity, original identity: generous spacing, clear hierarchy, rounded professional cards, accessible contrast, skeleton loading, good empty states, clear error states.
- Avoid: casino aesthetics, flashing prices, excessive red/green, fake urgency, terminal-grade clutter on primary screens.
- Fully usable at iPhone viewport width (~390 px).
- Data freshness and DEMO labels are always visible where data is shown.

---

## 9. Long-term roadmap (design for, do not build yet)

Later milestones (v0.2+): portfolio builder with optimization methods, Monte Carlo and stress scenarios, paper trading with realistic fills, backtesting with no look-ahead bias, historical replay, journal + model-performance tracking with bounded adaptive weights, LLM provider abstraction (no-LLM mode always available), whitelisted-tool AI assistant, lightweight deterministic agent orchestration, watchlists/screeners, news/events, scheduler + notifications, additional asset classes with per-class capability status, broker adapter interface (execution levels A→D, only B+ ever with explicit safeguards), multi-user auth, cloud deployment.

v0.1 obligations toward this roadmap: clean provider interface + registry, decision output schema (Pydantic) compatible with the full spec, portfolio/transaction models general enough for paper trading, `broker` metadata field, and asset-class capability flags (`full / partial / data-only / unsupported`).

---

## 10. Session discipline

- At session start: read this file, read `docs/IMPLEMENTATION_PLAN.md`, read the current phase prompt, run `scripts/test.sh` to verify the previous checkpoint still passes. **If the previous phase's acceptance criteria fail, fix that first; do not start new phase work.**
- Plan concisely in `docs/IMPLEMENTATION_PLAN.md` (decisions, assumptions, trade-offs, limitations — not private chain-of-thought), then implement. Do not stop after planning.
- Ask the user only when a manual action is genuinely required (API key, accepting provider terms, credentials, authorizing a push).
- Keep the repository runnable after every work block, not just at phase end.
- End every phase with: tests/lint/type-check/build actually run, docs updated, a short factual phase report appended to `docs/IMPLEMENTATION_PLAN.md`, and the tagged checkpoint commit.
