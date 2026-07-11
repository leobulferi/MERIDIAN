# Architecture (as of Phase 1)

Short, current snapshot of what actually exists. See `docs/ROADMAP.md` for what's
planned and not yet built, and `CLAUDE.md` for the rules this architecture follows.

## Repository layout

```
apps/backend/     FastAPI app, domain models, db, Alembic migrations, tests
apps/frontend/    React + Vite PWA
packages/shared/  Hand-written TS types mirroring the backend's Pydantic schemas
data/local/       Gitignored runtime data: meridian.db, dev-server pid/logs
docs/, scripts/   Docs and dev scripts (setup/start/stop/test/backup)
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
  hand-maintained `sqlalchemy.url`). Current migration: `0001_initial_schema` creates
  `app_user`, `user_settings`, `audit_event`.
- **Domain models** (`meridian_backend/domain/models.py`): `User` (single implicit row
  in v0.1), `UserSettings` (language, base currency, theme, low-resource mode, demo
  mode), `AuditEvent` (append-only log of settings changes and future significant
  actions). Kept separate from the Pydantic API schemas in `domain/schemas.py` and from
  the HTTP routes in `api/v1/` (CLAUDE.md §4: domain ≠ routes).
- **API** (`api/v1/`): versioned under `/api/v1`.
  - `GET /system/health`, `GET /system/diagnostics` — real backend/DB/migration status,
    demo-mode flag, and (diagnostics only) environment info + LAN URLs for iPhone access.
  - `GET/PUT /setup/settings` — read/update `UserSettings`; `PUT` writes an `AuditEvent`.
- **Errors:** every error response is `{"error": {"code", "message", "details"}}`
  (`meridian_backend/errors.py`), registered as FastAPI exception handlers for
  validation errors, HTTP exceptions, and unhandled exceptions.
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
  date/percent formatting lives in `src/lib/format.ts`.
- **API client:** `src/lib/api.ts` (typed `fetch` wrapper, throws a typed `ApiError` for
  the backend's error envelope) + `src/lib/queries.ts` (TanStack Query hooks). Base URL
  defaults to the same host the page was loaded from, port `8000` — this is what makes
  the same build work from `localhost` and from a LAN IP (iPhone) without configuration.
- **Shared types:** `packages/shared/src/types.ts` is a hand-written mirror of the
  backend's Pydantic schemas, imported via the `@meridian/shared` path alias (see
  `vite.config.ts` / `tsconfig.app.json`). No build step or `package.json` yet — see that
  file's module docstring for when to switch to OpenAPI-generated types instead.
- **Design system:** `src/components/ui/` — Button, Card, Input, Select, Badge,
  Skeleton, EmptyState, ErrorState, PageHeader, Tooltip. Documented in
  `docs/DESIGN_SYSTEM.md`.
- **App shell & routing:** `src/app/AppShell.tsx` (desktop sidebar / mobile bottom nav)
  + `src/App.tsx` (routes). Only Home and Settings are functional in Phase 1; Portfolio,
  Markets, and Learn render `ComingLaterPage` — an explicit, localized "available in a
  later milestone" screen, not a fake-working stub.

## What is explicitly not here yet

No portfolios, transactions, market data providers, quant calculations, or decision
engine — those start in Phases 2–4 (`docs/ROADMAP.md`). Low Resource Mode and demo mode
are stored and surfaced everywhere already, but nothing yet *changes behavior* based on
them beyond the TanStack Query defaults in `src/lib/queryClient.ts` (no aggressive
polling) — real consumers (chart downsampling, provider polling, etc.) arrive with the
features that need them.
