# Meridian — Implementation Plan & Phase Log

Running log of decisions, assumptions, trade-offs, limitations, and factual per-phase
reports, per `CLAUDE.md` §10. Each phase appends a report here before its checkpoint
commit and tag.

---

## Phase 0 — Environment, Repository, and Quality Foundation

### Assumptions

- Target repository root is `/Users/leonardobulferi/MERIDIAN`; no prior git history
  existed (only `CLAUDE.md`, `docs/ROADMAP.md`, and `prompts/` were present).
- MIT license, per `CLAUDE.md` default (no user objection raised).
- No GitHub remote is created or pushed in this phase, per `CLAUDE.md` §5 — manual
  instructions live in `docs/GITHUB_SETUP.md`.

### Decisions

- **Backend**: `src/`-layout Python package `meridian_backend` under `apps/backend/`,
  configured with Ruff (lint), mypy (`strict = true`), and pytest. Only a placeholder
  package + `tests/test_sanity.py` exist — no FastAPI app code, per phase scope.
- **Frontend**: scaffolded with `npm create vite@latest . -- --template react-ts`, then
  customized: removed the default oxlint config and marketing template content in favor of
  ESLint 9 (flat config) + `typescript-eslint` + `eslint-plugin-react-hooks` +
  `eslint-plugin-react-refresh`, Prettier, and Vitest + React Testing Library + jsdom.
  TypeScript strict mode explicitly enabled (`strict`, `noUncheckedIndexedAccess`) in
  `tsconfig.app.json`. `App.tsx` is a minimal Phase-0 placeholder (no real screens, per
  scope) with one passing test.
- **Vite version pin (deviation from "latest")**: the npm registry's current `vite@latest`
  is 8.x, which depends on `rolldown` (Vite's new Rust bundler) and its
  platform-specific native binding packages (e.g. `@rolldown/binding-darwin-x64`), which
  declare `engines.node: ">=22.12.0"`. The development machine's installed Node is
  `v22.11.0` — just below that floor. With that combination, `npm install` reproducibly
  installed `rolldown` itself but silently skipped its required native binding package,
  a known class of npm optional-dependency bug
  (see the upstream issue linked directly in the resulting error:
  npm/cli#4828), breaking `vitest`/`vite build`. This was confirmed reproducible across
  multiple clean reinstalls (including a full `npm cache clean --force`) and via a
  minimal repro (`npm ls rolldown`, manual install of the missing binding). Rather than
  changing the machine's system-wide Node install (a `root`-owned standalone binary, not
  managed by a version manager — an invasive, hard-to-reverse, machine-wide change out of
  scope for a repository-level fix) or leaving the toolchain broken, the frontend was
  pinned to **Vite 6.4.x** + **`@vitejs/plugin-react` 4.7.x**, which depend on the
  mature, battle-tested Rollup/esbuild native-binary mechanism instead of Rolldown, and
  whose `engines.node` (`^18.0.0 || ^20.0.0 || >=22.0.0`) is satisfied cleanly by Node 18
  through 22 with no warnings. `vitest` is pinned to `^4.1.8`, which accepts Vite `^6`.
  This keeps the stated requirement ("Node ≥ 18 LTS") intact without depending on a Node
  patch version the target 2019 MacBook may not have. Documented for future phases: if
  the target machine's Node is later upgraded to ≥ 22.12 (or the ecosystem's optional-dep
  bug is fixed upstream), Vite can be bumped again — no application code depends on the
  bundler major.
- **CI**: `ubuntu-latest` runners (not `macos-latest`) — nothing in the toolchain is
  macOS-specific, and Ubuntu runners are faster/cheaper on GitHub Actions. Backend job
  pins Python 3.12; frontend job pins Node 20 (both comfortably satisfy the ≥3.11 / ≥18
  requirements and avoid the Node-version edge case above).
- **Scripts**: `scripts/start.sh`/`stop.sh` track dev-server PIDs under
  `data/local/run/` (gitignored). `scripts/start.sh`'s backend step is a no-op with a
  clear message until `apps/backend/src/meridian_backend/main.py` exists (Phase 1);
  it does not error. `scripts/backup.sh` copies `data/local` to `backups/<timestamp>/`
  (gitignored, local-only).

### Risks / limitations

- Node `v22.11.0` on the dev machine is a standalone system install (not via a version
  manager), so upgrading it in-place to clear the Rolldown/Vite-8 issue wasn't attempted;
  the Vite 6 pin sidesteps this instead. Revisit in a later phase if the ecosystem moves
  further ahead.
- Disk space on the dev machine was observed critically low during this phase (as little
  as ~900 MB free at one point on an ~11 GB allocated volume) before `npm cache clean`
  recovered headroom. `docs/SETUP_MAC.md` flags this for future setup; no repository
  changes address it directly since it's host-machine state, not project state.
- No FastAPI or React application code exists yet — by design, out of scope for Phase 0.

### Environment versions found (this session)

| Tool   | Version                                                                   |
| ------ | ------------------------------------------------------------------------- |
| Python | 3.13.5 (`/Library/Frameworks/Python.framework/Versions/3.13/bin/python3`) |
| Node   | v22.11.0 (`/usr/local/bin/node`, standalone install)                      |
| npm    | 10.9.0                                                                    |
| git    | 2.43.0                                                                    |

---

### Phase 0 report (factual, this session)

**What was built:**

- Git repository initialized on `main`; full directory skeleton
  (`apps/backend`, `apps/frontend`, `packages/shared`, `data/demo`, `data/local`,
  `docs`, `scripts`, `.github/workflows`).
- Root files: `.gitignore` (Python/Node/macOS/env/data/local/db/build artifacts),
  `.env.example`, `README.md`, `LICENSE` (MIT), `CONTRIBUTING.md`.
- Backend: `apps/backend/pyproject.toml` (Ruff + mypy strict + pytest), `.venv`,
  placeholder `meridian_backend` package, `tests/test_sanity.py`.
- Frontend: Vite 6 + React 19 + TypeScript strict + ESLint 9 + Prettier + Vitest +
  React Testing Library, one placeholder screen, one passing test.
- Scripts: `setup.sh`, `start.sh`, `stop.sh`, `test.sh`, `backup.sh` — all executable,
  idempotent, tested this session.
- CI: `.github/workflows/ci.yml`, mirrors `scripts/test.sh`, runs on `ubuntu-latest`.
- Docs: this file, `docs/GITHUB_SETUP.md`, `docs/SETUP_MAC.md`.

**Verification actually run this session (all passed):**

```
$ bash scripts/setup.sh
Python 3.13 OK / Node v22.11.0 OK / npm 10.9.0 OK / git 2.43.0 OK
Backend dependencies installed in apps/backend/.venv
Frontend dependencies installed

$ bash scripts/test.sh
Backend: ruff check      → All checks passed!
Backend: mypy             → Success: no issues found in 2 source files
Backend: pytest            → 2 passed
Frontend: eslint            → (clean)
Frontend: prettier --check   → All matched files use Prettier code style!
Frontend: tsc --noEmit        → (clean)
Frontend: vitest                → 1 test file, 1 test passed
→ All checks passed.

$ cd apps/frontend && npm run build
✓ 30 modules transformed, built in ~1.3s

$ bash scripts/start.sh   # frontend dev server only (no backend app yet)
VITE v6.4.3 ready — http://localhost:5173/
$ bash scripts/stop.sh    # stopped cleanly

$ bash scripts/backup.sh
Backed up data/local to backups/<timestamp>/

$ git status
clean after staging; no secrets, no data/local contents, no node_modules/.venv tracked
(verified via `git status --ignored` and `git check-ignore -v`)
```

**Versions found:** Python 3.13.5, Node v22.11.0, npm 10.9.0, git 2.43.0 — see table
above. All exceed the phase's minimums (Python ≥ 3.11, Node ≥ 18).

**Deviations from the prompt (both explained in "Decisions" above):**

1. Frontend pinned to Vite `^6.4.3` / `@vitejs/plugin-react` `^4.7.0` instead of the
   npm registry's `latest` (currently 8.x), to avoid a reproducible npm
   optional-dependency install failure with Vite 8's Rolldown bundler on this
   machine's Node version (v22.11.0, just under Rolldown's `>=22.12.0` floor).
2. CI runs on `ubuntu-latest`, not a macOS runner — nothing in the toolchain is
   macOS-specific, and Ubuntu runners are the standard, faster/cheaper default.

**Known environment risk carried forward:** the dev machine's disk briefly dropped to
~900 MB free during this session (a shared sandbox scratch volume separately hit 0
bytes free mid-session, transiently blocking all shell commands until it recovered).
`npm cache clean --force` recovered headroom. Keep an eye on free disk space before
`npm install`-heavy work in later phases; see `docs/SETUP_MAC.md` §2.

**Everything else in the acceptance criteria passed as specified. No FastAPI or React
application code was written, per phase scope.**

---

## Phase 1 — Walking Skeleton: Backend, PWA, Database, i18n, Design System, Demo Mode

### Environment note

This session ran on Windows 11 (Git Bash), not the macOS dev machine Phase 0 was built
on. `scripts/setup.sh`/`start.sh`/`test.sh` needed a small cross-platform fix first
(venv activation lives at `.venv/Scripts/activate` on Windows, not `.venv/bin/activate`
— all three scripts now auto-detect whichever exists) before Phase 1 work began; that
fix is a separate, already-applied commit. Python 3.14.6 and Node v24.18.0 were used
here (both comfortably exceed the ≥3.11 / ≥18 floors); CI still pins Python 3.12 / Node
20 on `ubuntu-latest` per the Phase 0 decision.

### Decisions

- **Backend dependencies**: FastAPI, Uvicorn, Pydantic Settings, SQLModel, Alembic,
  structlog — all current stable versions, no pins beyond a `>=` floor (installed
  cleanly on Python 3.14: FastAPI 0.139.0, SQLAlchemy 2.0.51).
- **Single implicit user**: `User` is still its own table/row (not folded into
  `UserSettings`) so the foreign-key shape is ready for real multi-user auth post-v0.1
  without a migration rewrite, per CLAUDE.md §9.
- **Currency validation**: base currency is a free-text field validated against an
  explicit `ALLOWED_CURRENCIES` set (`EUR`, `USD`, `GBP`, `CHF`) via a Pydantic
  `field_validator`, rather than a fixed `Enum` — easier to extend later without a
  schema migration for the enum type.
- **Migrations wired to runtime settings**: `alembic/env.py` reads
  `meridian_backend.config.get_settings().database_url` at run time instead of a
  hand-maintained `sqlalchemy.url` in `alembic.ini`, so `.env` stays the single source
  of truth for the DB location.
- **LAN IP detection**: `meridian_backend/network.py` uses a UDP "connect" (no packet
  actually sent) to pick the outbound interface — works fully offline, no external
  dependency. `scripts/start.sh` asks the backend's own `/system/diagnostics` endpoint
  for the LAN URLs (via a short Python one-liner in the already-activated venv) rather
  than re-implementing OS-specific IP detection in bash.
- **Tailwind v4, CSS-first**: tokens live in `src/index.css` under `@theme` (no
  `tailwind.config.js`) — colors, radii, and font are the only tokens defined; dark-only
  (no light theme), per CLAUDE.md §8's "dark by default" and the phase's "theme note"
  (not a real toggle) requirement.
- **`packages/shared` has no build step yet**: `src/types.ts` is a hand-written mirror
  of the backend Pydantic schemas, imported via a `@meridian/shared` path alias
  (`tsconfig.app.json` `paths` + `vite.config.ts` `resolve.alias`) — no `package.json`,
  no codegen. Documented in the file's own docstring as the seam to replace with
  OpenAPI-generated types if the surface grows.
- **PWA icons generated, not hand-drawn**: `apps/frontend/scripts/generate-pwa-icons.mjs`
  is a ~100-line, zero-dependency Node+zlib PNG encoder that rasterizes the same mark as
  `public/favicon.svg` (a circle bisected by a vertical line — "a meridian line on a
  globe") at the sizes the manifest and Apple need. Avoids adding an image-processing
  dependency (e.g. `sharp`) for a one-time asset generation step.
- **Mobile nav is a bottom bar, not a hamburger**: simpler state (no overlay/drawer to
  manage) and standard for PWAs; the prompt allowed either.
- **Language switcher persists immediately** (not batched behind the "Save settings"
  button used by currency/low-resource/demo-mode): found via manual browser testing
  (see Verification below) that batching it caused a real bug — switching language
  previews instantly client-side (`i18n.changeLanguage`, cached to `localStorage`), but
  without an immediate backend save, a page reload re-fetched the *old* language from
  the backend into the form while the UI chrome stayed in the *new* language (from
  `localStorage`), so the dropdown and the surrounding text disagreed. Fixed by having
  the language `<select>`'s `onChange` call the update mutation directly.

### Risks / limitations

- `packages/shared/src/types.ts` is hand-maintained; it will drift from the backend
  schemas if one side changes without the other. Low risk at this size (4 endpoints),
  but worth revisiting before Phase 2 adds portfolios/transactions.
- The PWA is not yet tested installed on an actual iPhone Safari session (only verified
  via a headless-Chromium check plus manifest/service-worker generation succeeding) —
  no iPhone was available this session. `docs/IPHONE_ACCESS.md` documents the manual
  steps; a real device check is still worth doing before relying on it.
- `vi.spyOn` is used to mock `src/lib/api.ts` functions in frontend tests rather than
  mocking `fetch` directly — faster/simpler, but it means the tests don't exercise the
  actual `fetch` call or URL construction in `api.ts`. Acceptable for Phase 1 given the
  API surface is thin; worth adding a thin integration test against a real (or MSW-mocked)
  HTTP layer once the API surface grows.

### Verification actually run this session

```
$ bash scripts/test.sh
Backend: ruff check    → All checks passed!
Backend: mypy           → Success: no issues found in 26 source files
Backend: pytest          → 10 passed
Frontend: eslint          → (clean)
Frontend: prettier --check → All matched files use Prettier code style!
Frontend: tsc --noEmit      → (clean)
Frontend: vitest              → 3 test files, 13 tests passed
→ All checks passed.

$ cd apps/frontend && npm run build
✓ 144 modules transformed, built in ~1.3s
PWA v1.3.0 — precache 14 entries (369.77 KiB), dist/sw.js + workbox runtime generated

$ rm data/local/meridian.db && bash scripts/start.sh   # clean-state boot
==> Applying database migrations
INFO  [alembic] Running upgrade  -> 51a8f2d86efb, initial schema: app_user, user_settings, audit_event
==> Starting backend dev server → http://127.0.0.1:8000
==> Starting frontend dev server → http://127.0.0.1:5173
==> iPhone / LAN access → http://10.0.6.218:8000 / http://10.0.6.218:5173

$ curl http://127.0.0.1:8000/api/v1/system/health
{"status":"ok","app_version":"0.1.0","demo_mode":true,"backend":{"status":"ok",...},
 "database":{"status":"ok",...,"up_to_date":true},"generated_at":"..."}

$ bash scripts/stop.sh
Stopped backend / Stopped frontend

$ git status
clean after staging; no .env, no meridian.db, no .venv/node_modules tracked
(data/local/meridian.db confirmed gitignored via `git status --ignored`)
```

**Manual browser verification** (headless Chromium via Playwright, installed to a
scratch directory outside the repo — not a project dependency): both dev servers
started with `scripts/start.sh`, then checked at 1280×800 (desktop) and 390×844
(mobile, iPhone-width) viewports:

- Home page: welcome card, system status card showing real `ok`/`ok`/"Aggiornate"/
  `0.1.0` from the live backend, DEMO badge visible in the shell — all correct on both
  viewports.
- Settings page: language/currency selects, theme note, low-resource and demo-mode
  toggles (with the Low Resource Mode tooltip), Save button, and a Diagnostics section
  showing real environment/Python version/platform/LAN URLs and the iPhone hint — all
  correct on both viewports.
- Portfolio (and by extension Markets/Learn): renders the honest "Disponibile in una
  versione futura" empty state, not a fake-working stub.
- Switching the language selector to English updated the entire UI instantly with full
  translation coverage, no missing strings; found and fixed the persistence bug
  described above using this same check.
- Zero browser console errors across all pages/viewports checked.
- The mobile bottom nav briefly appeared to overlap the Diagnostics card in a
  `fullPage` screenshot — confirmed via a real scrolled-viewport screenshot that this is
  a known Chromium `fullPage`-screenshot artifact with `position: fixed` elements, not
  an actual rendering bug; real scrolling behaves correctly.

### Deviations from the prompt

None beyond the implementation choices already called out in "Decisions" above (all
within the prompt's stated flexibility, e.g. "hand-write shared types," "mobile
bottom/hamburger").

### Phase 1 report (factual, this session)

**What was built:** everything in the Phase 1 prompt's Scope section — FastAPI app
factory with structured logging, standardized error envelope, restricted CORS; SQLite +
Alembic with the `app_user`/`user_settings`/`audit_event` initial migration;
health/diagnostics/settings endpoints; demo-mode and low-resource-mode flags exposed
end-to-end; installable dark PWA with an original logo/icon set; Tailwind v4 design
system with the 10 requested base components; Italian-default/English-complete i18n
with locale-aware formatting utilities; TanStack Query + a hand-written typed API
client; app shell with desktop sidebar / mobile bottom nav and all 5 routes (Home and
Settings functional, Portfolio/Markets/Learn as honest placeholders); `scripts/start.sh`
now runs migrations and prints LAN URLs; `docs/IPHONE_ACCESS.md`,
`docs/ARCHITECTURE.md`, `docs/DESIGN_SYSTEM.md` written.

**Tests added:** 10 backend (health, diagnostics, settings GET/PUT + validation
rejection, audit event write, migration-up-from-empty) + 13 frontend (i18n language
switch on a real screen, health-card loading/error/success states, settings form load/
toggle/save, navigation across all 5 routes) — all passing, see Verification above.

**All Phase 1 acceptance criteria passed as specified**, including the one bug found and
fixed during manual verification (language-switch persistence, described above) before
this report was written.

---

## Phase 2 — Core Domain: Onboarding, Profile, Portfolios, Transactions, CSV Import, Dashboard

### Decisions

- **Domain models and schemas split into packages**, not appended to Phase 1's single
  `models.py`/`schemas.py` files (CLAUDE.md §7 "no giant monolithic files" — 8 new tables
  would have made those files unwieldy). `domain/models/` (`core.py` unchanged content
  from Phase 1, plus `profile.py`, `portfolio.py`, `instrument.py`, `position.py`,
  `transaction.py`) and `domain/schemas/` (same split), each with an `__init__.py`
  re-exporting everything so existing `from meridian_backend.domain.models import X`
  imports and `alembic/env.py`'s `from meridian_backend.domain import models` kept
  working unchanged.
- **Introduced a `domain/services/` layer** — Phase 1 explicitly had none beyond one
  helper function and flagged this as "worth a deliberate decision" once the domain grew.
  One module per concern (`profile_service`, `portfolio_service`, `instrument_service`,
  `position_service`, `transaction_service`, `csv_import_service`, `dashboard_service`,
  `demo_service`); routes stay thin (parse request → call service → serialize).
- **Money fields are Python `float`, not `Decimal`.** Documented, deliberate simplification
  for a v0.1 walking skeleton with no real trading — using `Decimal` would need a custom
  SQLAlchemy `TypeDecorator` (SQLite has no native decimal type) and touch every schema.
  All financial tests use `pytest.approx`; **revisit before any phase that executes real
  trades or displays money to the cent in a way users might reconcile against a bank
  statement.**
- **Position is the authoritative current-holdings snapshot**, updated by two paths that
  share the same weighted-average cost-basis formula: manual entry
  (`position_service.manual_upsert_position`) and transaction recording
  (`transaction_service._apply_buy`). A SELL never changes the remaining shares' average
  cost (standard weighted-average-cost convention) and never computes realized P&L — no
  price/proceeds history exists to make that number honest yet (Phase 3+ territory).
- **`TransactionCreate.amount` is never trusted from the client for BUY/SELL** — the
  service always computes it (`quantity × price ± fees`) from validated inputs; for
  DIVIDEND/FEE/DEPOSIT/WITHDRAWAL the client supplies `amount` directly (there's nothing
  else to derive it from). This is the one place a schema field's value is silently
  overridden by the service rather than validated-and-used, done deliberately so the cash
  ledger can never be forged by a malformed request.
- **Invariants raise a new `DomainError`** (`errors.py`), given its own exception handler
  producing the same `{"error": {code, message, details}}` envelope Phase 1 established,
  with a stable machine-readable `code` (`oversell`, `negative_cash`,
  `cannot_delete_demo_portfolio`, `portfolio_not_found`, etc.) the frontend keys off of
  rather than parsing message text.
- **Pagination**: `domain/schemas/pagination.py: Page[T]` (`items`/`total`/`page`/
  `page_size`), `?page=&page_size=` query params — the first pattern of its kind in this
  codebase (Phase 1 had no list endpoints), now used by every list route.
- **CSV import is a two-request flow** (`POST /csv-import/preview` — headers + suggested
  mapping, no DB writes; `POST /csv-import/{account_id}?dry_run=` — validates every row
  independently and either rolls back (`dry_run=true`) or commits (`dry_run=false`)).
  Row-level failures never abort the batch; each rejected row carries a `reason_code` +
  `reason_message`. The mapping-suggestion heuristic matches normalized header names
  against a small synonym table (`_HEADER_SYNONYMS`) — good enough for common broker
  export conventions without hardcoding to Scalable Capital specifically, per CLAUDE.md
  §9's "generic CSV mapping" requirement.
- **CSV upload safety** (CLAUDE.md §6): 2 MB size limit and `.csv`-extension check before
  any parsing; the client-supplied filename is *never* used to build a filesystem path
  (only its extension is read) — bytes are parsed via a `tempfile.NamedTemporaryFile`
  with its own randomly generated name, so path traversal via filename is structurally
  impossible rather than merely filtered. Verified with a test uploading filename
  `../../../../etc/passwd.csv` containing valid CSV content — imports normally, proving
  the traversal attempt has no effect.
- **Demo portfolio seeding does *not* create a `Goal`.** Originally it did (per the seed
  fixture design), but manual browser verification (see below) surfaced that `Goal`
  belongs to the single shared user's `FinancialProfile`, not to a specific portfolio
  (CLAUDE.md §9's single-implicit-user model) — so a demo-seeded goal either duplicated
  on every reset or silently mixed unlabeled demo data into what would be the real user's
  own goal list. Removed from `data/demo/portfolio_seed.json` and `demo_service.py`
  entirely rather than half-fixing it (e.g. an `is_demo` flag on `Goal` would still leave
  demo and real goals sharing one list). The demo portfolio's positions/transactions/cash
  don't have this problem since they're genuinely portfolio-scoped.
- **Demo reset is blocked from the delete API** (`cannot_delete_demo_portfolio`) but
  `demo_service.reset_demo_data` internally calls `portfolio_service.delete_portfolio(...,
  force=True)` to replace it — a `force` kwarg only that internal caller ever passes, not
  reachable from any route.
- **Dashboard currency handling is deliberately conservative**: `total_in_base_currency`
  and the asset-class allocation chart only sum amounts already in the portfolio's base
  currency; if any value exists in another currency, the total is `null` with an
  explanatory `total_in_base_currency_note` rather than a fabricated FX-converted figure
  (no FX conversion exists in v0.1). Per-currency breakdowns (`total_invested_by_currency`,
  `cash_by_currency`, `allocation_by_currency`) always show everything, so no data is
  hidden — only the single combined number is withheld when it would be dishonest.
- **Frontend kept hand-written shared types** (`packages/shared/src/types.ts`, now ~350
  lines) rather than introducing OpenAPI codegen, which Phase 1 flagged as "worth
  revisiting." Decided against switching mid-phase: it would add new build tooling
  (a codegen script wired into `setup.sh`/CI) on top of an already large phase; the
  hand-written file stayed manageable by mirroring the backend's schema-package split
  section-by-section. **Revisit before Phase 3**, which will roughly double the schema
  surface again with market data / quant types.
- **Transaction log has no update/delete.** Reversing a past BUY/SELL's effect on
  position cost-basis and cash would need either a full ledger replay or bespoke reversal
  logic; out of scope for a v0.1 walking skeleton and not required by the phase's
  acceptance criteria. Documented as a known gap, not silently missing.
- **The transaction-entry form only supports BUY/SELL when an instrument has been
  selected** via a search-or-create picker (`PortfolioDetailPage`'s `InstrumentPicker`)
  — the backend's `/transactions` endpoint requires a resolved `instrument_id`, unlike
  CSV import and manual position entry, which can resolve instruments by name on the
  server side. The Add-button is disabled until an instrument is chosen, never silently
  submits an incomplete BUY.

### Risks / limitations

- Float-based money math (see Decisions) — acceptable now, must be revisited before real
  money precision matters.
- No transaction edit/delete (see Decisions).
- Goals are user-level, not portfolio-level or even account-currency-aware; a user with
  multiple portfolios in different currencies would see the same goal list and the same
  `current_amount` computed against whichever portfolio's dashboard is open — acceptable
  for the v0.1 single-portfolio-focused UI but worth revisiting if multi-portfolio use
  becomes central.
- CSV column-mapping heuristic is a small fixed synonym table, not fuzzy-matched — an
  unusually named broker export may need every column mapped manually. Acceptable since
  the mapping step always shows all fields regardless of suggestion accuracy.
- `packages/shared/src/types.ts` hand-maintenance risk (see Decisions) is now larger than
  Phase 1's own risk note anticipated.

### Verification actually run this session

```
$ bash scripts/test.sh
Backend: ruff check   → All checks passed!
Backend: mypy          → Success: no issues found in 66 source files
Backend: pytest         → 55 passed
Frontend: eslint         → (clean)
Frontend: prettier --check → All matched files use Prettier code style!
Frontend: tsc --noEmit      → (clean)
Frontend: vitest              → 5 test files, 26 tests passed
→ All checks passed.

$ cd apps/frontend && npm run build
✓ 149 modules transformed, built in ~2.7s
PWA v1.3.0 — precache 14 entries (431.33 KiB)

$ cd apps/backend && alembic upgrade head   # against the real Phase-1 dev DB, not a
                                             # synthetic fixture — data/local/meridian.db
                                             # backed up first, confirmed pre-migration
                                             # tables = exactly Phase 1's 4 tables
INFO [alembic] Running upgrade 51a8f2d86efb -> 1be902a24045, core domain: ...
# post-migration: all 13 tables present (4 Phase-1 + 9 Phase-2), no data loss
```

**Migration tests** (`tests/test_migrations.py`): up-from-empty asserts all 13 tables
exist; a second test explicitly stamps a fresh DB at the Phase-1 revision only, inserts a
row, upgrades to head, and asserts both the new tables exist *and* the pre-existing row
survived untouched — the literal "up from empty and from phase-1 DB" acceptance
criterion, plus the real dev-DB migration above.

**Hand-verified end-to-end scenario** (via `curl` against the live `scripts/start.sh`
backend, numbers computed by hand first, then compared to the API response):

1. `PUT /setup/profile` (loss_tolerance=medium, employment_stability=stable,
   essential_monthly_expenses=1500, emergency_fund_amount=6000, initial_capital=5000,
   monthly_contribution=200, horizon_years=8) →
   willingness=**medium** (direct from loss_tolerance ✓), ability: baseline
   MEDIUM(1) + stable(+1) + emergency fund 6000/1500=4mo (adequate, no adjustment) = HIGH
   ✓, liquidity reserve: stable→3mo×1500=4500, existing 6000 → max(0, 4500−6000)=**0** ✓.
2. `POST /goals` (target_amount=50000) → required: contributions =
   5000+200×12×8=24200; coverage=24200/50000=0.484<0.6 → **high** ✓.
3. Portfolio → Account → 3 transactions: DEPOSIT 5000; BUY 20@50 fee 10 (cost 1010,
   avg_cost 1010/20=**50.5**); BUY 10@55 fee 5 (combined cost 1010+555=1565, qty 30,
   avg_cost 1565/30=**52.1667**); SELL 5@60 fee 2 (proceeds 5×60−2=**298**, qty→**25**,
   avg_cost unchanged **52.1667**). API returned exactly these values for every step.
4. Dashboard: cash = 5000−1010−555+298=**3733** ✓; invested = 25×52.1667=**1304.1667**
   ✓; total = **5037.1667** ✓; goal progress = 5037.1667/50000=**10.074%** ✓.
5. CSV round trip: downloaded `/csv-import/template`, filled a 2-row file (deposit +
   buy), imported with `dry_run=false` — resulting position: quantity **15**, avg_cost
   (15×80+3)/15=**80.2**, matching hand calculation exactly.
6. Demo: `POST /demo/reset` → `is_demo=true`; `DELETE` on it → `400
   cannot_delete_demo_portfolio`.

**Manual browser verification** (headless Chromium via Playwright, same approach as
Phase 1 — installed to a scratch directory, not a project dependency): both dev servers
started with `scripts/start.sh`, the demo portfolio seeded via the API, then every new
route (`/`, `/onboarding`, `/portfolio`, `/portfolio/1`, `/settings`) checked at
1280×800 (desktop) and 390×844 (iPhone-width) viewports, plus an IT→EN language-switch
check on Home.

- All five routes rendered correctly at both viewports; tables that don't fit at
  390px scroll horizontally inside their own container rather than overflowing the page.
- Language switch on Settings correctly changed Home's content to English
  ("Welcome to Meridian") immediately, no missing strings.
- **Found and fixed three real bugs during this pass, all before this report was
  written:**
  1. `scripts/reset_demo.sh` crashed with `sqlalchemy.orm.exc.DetachedInstanceError` —
     `demo_reset.py`'s CLI entrypoint read `portfolio.name`/`.id` *after* its `Session`
     context manager had already closed. Only running the actual script (not just the
     API route, which stays inside a request-scoped session) caught this. Fixed by
     reading the needed attributes before the `with` block exits; added a regression
     test (`test_demo_reset_cli_entrypoint_runs_without_detached_instance_error`) that
     imports and runs `demo_reset.main()` directly.
  2. Home's dashboard section fired `GET /portfolios/-1/dashboard` (a 400) on every load
     when no portfolio exists yet — `useDashboardQuery` had no `enabled` guard, so the
     `-1` sentinel ID used before a real portfolio ID is known still triggered a request.
     Fixed by adding `enabled: portfolioId > 0`.
  3. The demo-goal duplication described in "Decisions" above — caught by literally
     seeing four duplicate "Demo goal: house deposit" entries stacked in a screenshot
     after resetting the demo portfolio multiple times during this same verification
     pass. Fixed by removing goal-seeding from the demo fixture entirely.
- Re-ran the full browser check after all three fixes: zero console errors on any route,
  any viewport.

### Deviations from the prompt

- CSV import is a two-request flow (`preview` then `import?dry_run=`) rather than a
  single endpoint, and the "3. Rivedi i risultati" step doubles as both the dry-run
  validation report and the post-commit result — the prompt's "preview → map → validate
  → import report" sequence is preserved but validate and import share one endpoint
  (toggled by `dry_run`) rather than being fully separate steps, to avoid uploading the
  same file three times.
- No `is_demo` flag exists on `Goal`/`Instrument` — only `Portfolio` carries it, since
  those are the only genuinely portfolio-scoped concepts in this data model (see the
  demo-goal decision above).
- Everything else matches the phase prompt's scope as specified.

### Phase 2 report (factual, this session)

**What was built:** the full core domain — `FinancialProfile` + `Goal` with a
deterministic willingness/ability/required-risk classifier and 4 inconsistency rules;
`Portfolio`/`Account`/`Instrument`/`InstrumentIdentifier`/`Position`/`Transaction`/
`CashBalance` with a transaction-recording engine enforcing the oversell and
negative-cash invariants; a generic CSV importer with safe upload handling; a dashboard
aggregation endpoint with honest mixed-currency handling; a DEMO portfolio seeded/reset
through the same code path as real data. Frontend: a 5-step onboarding wizard, portfolio
list + detail pages (accounts, positions, transactions, CSV import panel with a
search-or-create instrument picker), a real dashboard section on Home, 273 i18n keys per
locale (full IT/EN parity verified programmatically) covering every new screen.

**Tests added:** 55 backend (was 10 after Phase 1) — known-value cost-basis fixtures
(multiple buys, partial sell, fees), oversell/negative-cash invariant tests, profile
validation + all 4 inconsistency rules + willingness/ability/required known-value tests,
CSV good-file/malformed-row/oversized/wrong-extension/path-traversal tests, portfolio/
account CRUD + cascade-delete + demo-delete-guard tests, dashboard known-value +
mixed-currency tests, demo seed/reset/idempotency tests including the CLI regression
test — plus 26 frontend (was 13) covering onboarding step navigation + validation +
summary rendering, CSV import upload→mapping→validate→import flow (mocked API),
dashboard empty/demo/populated states. All passing; ruff, mypy, eslint, and prettier all
clean; production build succeeds.

**All Phase 2 acceptance criteria passed as specified**, including three real bugs found
and fixed during hand/browser verification (detailed above) before this report was
written: a CLI-only `DetachedInstanceError` in `scripts/reset_demo.sh`, a spurious
dashboard request when no portfolio exists yet, and demo-goal duplication on repeated
resets.
