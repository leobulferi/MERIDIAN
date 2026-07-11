# PHASE 1 — Walking Skeleton: Backend, PWA, Database, i18n, Design System, Demo Mode

Read `CLAUDE.md`. Gate: run `bash scripts/test.sh` and verify tag `phase-0-complete` exists and passes. If not, repair Phase 0 first.

## Objective

A running end-to-end application: FastAPI backend + SQLite with migrations, installable dark-themed bilingual React PWA, app shell navigation, health/diagnostics, and a demo-mode flag. No financial features yet — but everything real, no placeholders in delivered scope.

## Scope

### Backend (`apps/backend`)

1. FastAPI application factory; settings via Pydantic Settings reading `.env` (with safe defaults); structured logging; standardized error envelope `{error: {code, message, details}}`; restricted CORS (localhost + LAN origin).
2. SQLite at `data/local/meridian.db` via SQLModel/SQLAlchemy; Alembic configured; **initial migration** with tables needed now: `User` (single implicit user row), `UserSettings` (language, base_currency, theme, low_resource_mode, demo_mode), `AuditEvent`.
3. Endpoints:
   - `GET /api/v1/system/health` — backend, database, migration status, demo-mode flag, app version.
   - `GET /api/v1/system/diagnostics` — same plus environment info and local-network URL(s) for iPhone access.
   - `GET/PUT /api/v1/setup/settings` — read/update UserSettings with validation; writes an AuditEvent.
4. Demo-mode flag: ON by default on first run; stored in UserSettings; exposed everywhere via health endpoint. (Demo _data seeding_ comes in Phase 2.)
5. Low Resource Mode flag: ON by default; no behavior consumers yet beyond exposure in settings/health — later phases read it.

### Frontend (`apps/frontend`)

6. PWA: manifest, icons, installability on macOS Safari/Chrome; simple original SVG logo + wordmark (geometric, restrained; no copied brand).
7. Dark-by-default design system: Tailwind config with design tokens (colors, spacing, radii, typography), base components (Button, Card, Input, Select, Badge, Skeleton, EmptyState, ErrorState, PageHeader, tooltip). Accessible contrast. Document tokens briefly in `docs/DESIGN_SYSTEM.md`.
8. App shell + navigation (desktop sidebar, mobile bottom/hamburger) with routes: Home, Portfolio, Markets, Learn, Settings. Only Home, Settings and a Diagnostics view are functional this phase; other routes render an honest localized "Available in a later milestone" screen (clearly not fake-working UI — this is the sanctioned form of not-yet-built).
9. i18n: react-i18next (or equivalent), **Italian default + complete English**, all strings via keys, locale-aware number/currency/date/percent formatting utilities, language switcher in Settings persisted to backend settings.
10. TanStack Query wired to the API with typed client (generate types from OpenAPI or hand-write shared types in `packages/shared`).
11. Home (this phase): welcome card, system status card fed by `/system/health` (backend, DB, demo-mode badge, freshness placeholder pattern), DEMO badge in the shell whenever demo_mode is true.
12. Settings: language, base currency, theme note, low-resource toggle, demo-mode toggle, and a Diagnostics section rendering `/system/diagnostics` including the LAN URL with a short "open this on your iPhone" hint.

### Docs & scripts

13. Update `scripts/start.sh` to run migrations then start both servers; print local + LAN URLs. Create `docs/IPHONE_ACCESS.md` and `docs/ARCHITECTURE.md` (current, honest, short).

## Out of scope

Portfolios, onboarding, market data, quant, decisions, charts, notifications, scheduler.

## Tests

- Backend: health/diagnostics endpoint tests; settings GET/PUT validation tests (reject bad language/currency); migration up-from-empty test; AuditEvent written on settings change.
- Frontend: i18n renders both languages for a sample screen; settings form logic; navigation renders all routes; health status card handles loading/error/success (mocked).

## Acceptance criteria

- [ ] `bash scripts/start.sh` boots both servers from a clean `data/local`; migrations apply automatically.
- [ ] App is installable as a PWA; UI is dark and usable at 390 px width.
- [ ] Full Italian and English coverage of all delivered strings; switch persists.
- [ ] Health + diagnostics endpoints return real data; frontend displays them.
- [ ] DEMO badge visible when demo_mode is on.
- [ ] `bash scripts/test.sh` passes; frontend production build succeeds; `git status` clean.

## Commands

```bash
bash scripts/test.sh
bash scripts/start.sh   # manual smoke check, then stop
cd apps/frontend && npm run build
```

## Checkpoint

Tag `phase-1-complete`. Append Phase 1 report (built/deviations/limitations) to `docs/IMPLEMENTATION_PLAN.md`. Stop and summarize. Do not begin Phase 2.
