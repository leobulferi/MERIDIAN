# Architecture (as of Phase 2)

Short, current snapshot of what actually exists. See `docs/ROADMAP.md` for what's
planned and not yet built, and `CLAUDE.md` for the rules this architecture follows.

## Repository layout

```
apps/backend/     FastAPI app, domain models, db, Alembic migrations, tests
apps/frontend/    React + Vite PWA
packages/shared/  Hand-written TS types mirroring the backend's Pydantic schemas
data/local/       Gitignored runtime data: meridian.db, dev-server pid/logs
data/demo/        Committed DEMO portfolio seed fixture (portfolio_seed.json)
docs/, scripts/   Docs and dev scripts (setup/start/stop/test/backup/reset_demo)
```

## Backend (`apps/backend`)

- **Framework:** FastAPI, created via an application factory
  (`meridian_backend/app.py: create_app()`), served by Uvicorn
  (`meridian_backend/main.py`).
- **Settings:** `meridian_backend/config.py` — Pydantic Settings reading `MERIDIAN_*`
  env vars / `.env` at the repo root, all with safe defaults (the app runs with no
  `.env` file at all).
- **Database:** SQLite at `data/local/meridian.db` via SQLModel (SQLAlchemy 2.0 +
  Pydantic-style models). Engine/session live in `meridian_backend/db/session.py`.
- **Migrations:** Alembic, configured in `apps/backend/alembic/` and driven by the same
  `Settings.database_url` (`alembic/env.py` reads it at runtime — there is no separate,
  hand-maintained `sqlalchemy.url`). Migrations: `0001_initial_schema` (`app_user`,
  `user_settings`, `audit_event`); `0002_core_domain` (`financial_profile`, `goal`,
  `portfolio`, `account`, `instrument`, `instrument_identifier`, `position`,
  `transaction`, `cash_balance`).
- **Domain models** (`meridian_backend/domain/models/`, one module per concept — split
  from a single file once Phase 2 added 8 more tables): `core.py` (`User`,
  `UserSettings`, `AuditEvent`), `profile.py` (`FinancialProfile`, `Goal`),
  `portfolio.py` (`Portfolio`, `Account`), `instrument.py` (`Instrument`,
  `InstrumentIdentifier`, the asset-class → capability-status matrix), `position.py`
  (`Position`), `transaction.py` (`Transaction`, `CashBalance`). The package `__init__.py`
  re-exports everything so `from meridian_backend.domain.models import X` still works.
  Kept separate from the Pydantic API schemas (`domain/schemas/`, split the same way) and
  from the HTTP routes in `api/v1/` (CLAUDE.md §4: domain ≠ routes).
- **Domain services** (`meridian_backend/domain/services/`, new in Phase 2 — Phase 1 had
  none): business logic and derived-quantity calculations live here, not in routes or
  React. `profile_service.py` (willingness/ability/required-risk classification,
  inconsistency rules, liquidity reserve — CLAUDE.md §5), `portfolio_service.py`
  (portfolio/account CRUD, cascade delete), `instrument_service.py` (find-or-create by
  ticker/ISIN/name), `position_service.py` (manual entry, weighted-average cost-basis
  merge), `transaction_service.py` (the core ledger engine: BUY/SELL/DIVIDEND/FEE/
  DEPOSIT/WITHDRAWAL, cost basis, cash balance, the oversell/negative-cash invariants),
  `csv_import_service.py` (upload → preview → mapping → row-level validate/import),
  `dashboard_service.py` (aggregation, honest mixed-currency handling),
  `demo_service.py` (seeds/resets the DEMO portfolio through the same transaction path
  as any real user, from `data/demo/portfolio_seed.json`).
- **API** (`api/v1/`): versioned under `/api/v1`.
  - `GET /system/health`, `GET /system/diagnostics` — real backend/DB/migration status,
    demo-mode flag, and (diagnostics only) environment info + LAN URLs for iPhone access.
  - `GET/PUT /setup/settings` — read/update `UserSettings`; `PUT` writes an `AuditEvent`.
  - `GET/PUT /setup/profile` — the onboarding wizard's `FinancialProfile`, always
    returned with the computed `summary` (willingness/ability/required + inconsistencies
    + proposed liquidity reserve).
  - `GET/POST /goals`, `GET/PUT/DELETE /goals/{id}`.
  - `GET/POST /portfolios`, `GET/PUT/DELETE /portfolios/{id}` (list is paginated;
    deleting the DEMO portfolio is blocked — `scripts/reset_demo.sh` is the only way to
    reset it), `GET/POST /portfolios/{id}/accounts`,
    `GET/PUT/DELETE /accounts/{id}`, `GET /portfolios/{id}/dashboard`.
  - `GET/POST /instruments` (paginated search/create), `GET/POST /positions`,
    `GET/PUT/DELETE /positions/{id}` (manual entry, paginated list),
    `GET/POST /transactions`, `GET /transactions/{id}` (paginated list; no
    update/delete — reversing a past transaction's position/cash effects is out of scope
    for v0.1).
  - `GET /csv-import/template`, `POST /csv-import/preview`,
    `POST /csv-import/{account_id}?dry_run=` — generic column-mapping importer; broker-
    specific adapters can later produce the same row shape this consumes.
  - `POST /demo/reset` — same reset `scripts/reset_demo.sh` runs, exposed for the
    Settings page's "Reset demo portfolio" button.
- **Errors:** every error response is `{"error": {"code", "message", "details"}}`
  (`meridian_backend/errors.py`), registered as FastAPI exception handlers for
  validation errors, HTTP exceptions, domain invariant violations (`DomainError` — e.g.
  `oversell`, `negative_cash`, `cannot_delete_demo_portfolio`), and unhandled exceptions.
- **Pagination:** `domain/schemas/pagination.py: Page[T]` (`items`, `total`, `page`,
  `page_size`), the pattern every list endpoint added from Phase 2 onward uses.
- **CORS:** restricted to `MERIDIAN_ALLOWED_ORIGINS` (defaults to localhost origins only).
- **Logging:** structlog, console-rendered in development, JSON in production
  (`meridian_backend/logging.py`).

## Frontend (`apps/frontend`)

- **Stack:** React 19 + TypeScript (strict) + Vite 6, Tailwind CSS v4 (CSS-first
  `@theme` tokens in `src/index.css` — dark theme only, no light mode in v0.1),
  TanStack Query, React Router, react-i18next.
- **PWA:** `vite-plugin-pwa` generates the manifest and service worker at build time;
  icons are generated from a small zero-dependency script
  (`apps/frontend/scripts/generate-pwa-icons.mjs`) drawing the same mark as
  `public/favicon.svg`.
- **i18n:** `src/i18n/` — Italian (default) and English resources bundled synchronously
  (no lazy backend), persisted to `localStorage` on change and synced from/to the
  backend's `UserSettings.language` in the Settings page. Locale-aware number/currency/
  date/percent formatting lives in `src/lib/format.ts`. 273 keys per locale as of Phase 2
  (full IT/EN parity verified programmatically), covering the onboarding wizard, portfolio
  screens, and CSV import flow in addition to Phase 1's surfaces.
- **API client:** `src/lib/api.ts` (typed `fetch` wrapper, throws a typed `ApiError` for
  the backend's error envelope, plus `FormData` helpers for CSV upload) +
  `src/lib/queries.ts` (TanStack Query hooks for every endpoint). Base URL defaults to
  the same host the page was loaded from, port `8000` — this is what makes the same
  build work from `localhost` and from a LAN IP (iPhone) without configuration.
- **Shared types:** `packages/shared/src/types.ts` is a hand-written mirror of the
  backend's Pydantic schemas, imported via the `@meridian/shared` path alias (see
  `vite.config.ts` / `tsconfig.app.json`). Phase 2 kept this hand-written (rather than
  switching to OpenAPI codegen, which Phase 1 flagged as worth reconsidering) to avoid
  adding new build tooling mid-phase; revisit before Phase 3 roughly doubles the schema
  surface again with market data.
- **Design system:** `src/components/ui/` — Button, Card, Input, Select, Badge,
  Skeleton, EmptyState, ErrorState, PageHeader, Tooltip. Documented in
  `docs/DESIGN_SYSTEM.md`. No new primitives were needed for Phase 2's screens.
- **App shell & routing:** `src/app/AppShell.tsx` (desktop sidebar / mobile bottom nav)
  + `src/App.tsx` (routes). Functional in Phase 2: Home (now with a real portfolio
  dashboard section), Settings, `/onboarding` (the multi-step financial-profile wizard),
  `/portfolio` (list + create), `/portfolio/:id` (accounts, positions, transactions, CSV
  import). Markets and Learn still render `ComingLaterPage` — an explicit, localized
  "available in a later milestone" screen, not a fake-working stub.
- **Portfolio screens** (`src/pages/portfolio/`): `PortfolioListPage`,
  `PortfolioDetailPage` (accounts, positions table + manual-entry form, transactions
  table + log-transaction form with a search-or-create instrument picker for BUY/SELL),
  `CsvImportPanel` (upload → column-mapping → dry-run validate → commit, with a
  per-row accepted/rejected report).
- **Onboarding** (`src/pages/OnboardingPage.tsx`): a 5-step wizard (basics, safety net,
  capital & goals, risk profile, summary) over `FinancialProfile` + `Goal`; the summary
  step surfaces the backend's willingness/ability/required-risk badges and
  inconsistency findings, each with a beginner explanation via i18n (CLAUDE.md §8).

## What is explicitly not here yet

No market data providers, quant calculations, or decision engine — those start in
Phases 3–4 (`docs/ROADMAP.md`). "Current value" on the dashboard is always cost basis,
explicitly labeled `at_cost_awaiting_market_data` — never a fabricated live price.
Transactions cannot be edited or deleted once recorded (would require reversing
position/cash effects; out of scope for v0.1). Multi-currency portfolios show correct
per-currency breakdowns but an honest `null` total (with an explanatory note) rather
than a fabricated FX-converted figure — FX conversion doesn't exist yet. Low Resource
Mode and demo mode are stored and surfaced everywhere; demo mode now has real behavior
behind it (the seeded DEMO portfolio), but Low Resource Mode still only affects the
TanStack Query defaults in `src/lib/queryClient.ts` — chart downsampling and provider
polling arrive with the features that need them (Phase 3+).
