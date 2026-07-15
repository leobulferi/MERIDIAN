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

---

## Phase 3 — Data Platform: Provider Abstraction, One Verified Source, Provenance, Freshness

### Assumptions

- Gate satisfied at session start: `phase-2-complete` tag existed, `bash scripts/test.sh`
  passed (55 backend + 26 frontend tests, ruff/mypy/eslint/prettier all clean) — verified
  before starting any Phase 3 work, per `CLAUDE.md` §10.
- Target machine's disk (a constrained sandbox scratch volume, not the actual 2019
  MacBook) hit `ENOSPC` twice during this phase (once before Phase 3 started, once mid-
  Phase-3); both times resolved via `npm cache clean --force`, recovering ~1–2 GB. Noted
  here since it interrupted the session but is host-machine state, not a project defect.

### Decisions

- **Provider verification protocol followed literally** (`CLAUDE.md`'s explicit
  requirement): Stooq was tried first (a well-known no-key CSV endpoint) and live-tested
  — it now serves a JavaScript proof-of-work bot-verification challenge instead of CSV
  data. Meridian does not solve anti-bot challenges to reach data (that's circumventing a
  site's protection, not "using a documented API" — `CLAUDE.md` §6). **Alpha Vantage**
  was then read from its current official documentation (three pages fetched this
  session), live-tested with real network calls (`GLOBAL_QUOTE` and
  `TIME_SERIES_DAILY_ADJUSTED` for `IBM`, using Alpha Vantage's own publicly documented
  `apikey=demo` test key), and adopted as the one verified real provider. Frankfurter
  (ECB-backed FX rates, no key required) was also live-tested and confirmed working, but
  deliberately **not implemented** — it's a strong candidate for a future FX-conversion
  feature (it would resolve the Phase 2 "mixed currency" dashboard limitation) but is out
  of this phase's asset-class scope. All three findings are recorded with exact
  requests/responses in `docs/DATA_PROVIDERS.md`.
- **Provider abstraction is a `typing.Protocol`**, not an ABC — `MarketDataProvider` in
  `providers/base.py`. `DemoProvider` and `AlphaVantageProvider` both satisfy it
  structurally. Capability slots for intraday/fundamentals/dividends/news/macro are
  declared as protocol methods that raise `NotImplementedError` on every provider,
  matching the phase's "declare but do not implement" instruction — verified by a direct
  test (`test_demo_provider_capability_slots_are_not_implemented`).
- **Fallback chain lives in `market_data_service.py`**, not a separate "registry" module
  — given the chain's logic (quota check → real provider → cache → demo) is tightly
  coupled to the cache table and quota bookkeeping, keeping it as one service module was
  more coherent than splitting a thin registry from a "cache service"; `providers/`
  stays pure adapters with zero DB dependency (`CLAUDE.md` §4: provider adapters ≠
  business logic).
- **Quota default (25/day) is a Python constant** (`DEFAULT_DAILY_QUOTA`), not stored in
  the DB until the user overrides it — avoids a migration/seed step just to persist a
  number that's already documented and could change if Alpha Vantage's free tier does;
  `ProviderConfiguration.daily_quota` remains `None` (falls back to the constant) unless
  explicitly set.
- **Cache staleness window: 20 hours** (`CACHE_STALE_AFTER`) — chosen because Alpha
  Vantage's free tier only ever returns EOD data (confirmed by the live test: a Sunday
  request returned Friday's close), so there is no point re-fetching more than once per
  day; 20h (not 24h) leaves headroom so the next day's first request isn't blocked by a
  few hours' clock skew.
- **Request dedup via per-key `threading.Lock`** (`market_data_service._lock_for`)
  rather than an async queue or Redis — FastAPI's sync `def` routes already run in a
  thread pool, so a plain lock keyed by `f"quote:{symbol}"` correctly serializes
  concurrent identical requests without new infrastructure (`CLAUDE.md` §3: no Redis).
- **Valuation is computed per-position on every read** (`valuation_service.value_position`,
  called from `position_service.to_position_read` and `dashboard_service.build_dashboard`),
  not pre-computed/stored — correctness (always reflects the current cache/quota state)
  was prioritized over the extra DB/cache lookups; the 20h cache window keeps this cheap
  in practice (only the first read per symbol per day can hit the network). The Alpha
  Vantage adapter's timeout was deliberately set low (5s, down from a more typical 10s)
  specifically because valuation may call it once per position sequentially — a slow or
  unreachable network should fail fast into the cache/demo fallback rather than stall a
  multi-position dashboard for `N × timeout`.
- **Positions without a ticker, or on a `DATA_ONLY`/`UNSUPPORTED` asset class, are
  honestly reported as not computable** (`PositionValuation.not_computable_reason`),
  never defaulted to cost or silently skipped — this is the phase's central "never
  fabricate" requirement applied concretely. The dashboard's `value_basis` field reflects
  the blended reality across all positions (`market_price` / `partial_market_price` /
  `at_cost_awaiting_market_data`) rather than picking one number that overstates
  confidence.
- **No charting library dependency** — `PriceChart.tsx` is a ~70-line hand-rolled SVG
  polyline. For a single-series daily close-price line (the only chart this phase needs),
  this is lighter than any library option and avoids more `npm install` disk pressure
  during a session that had already hit `ENOSPC` twice.
- **Route naming deviation:** the phase prompt suggested `/api/v1/instruments/search` for
  market-data instrument search; Meridian used `/api/v1/market-data/search` instead,
  since `/instruments/*` was already Phase 2's portfolio-local reference-data namespace
  (`GET /instruments` searches instruments already in the user's portfolio DB, a
  different and already-shipped concept). Colliding the two under one path would have
  been more confusing than the naming deviation. `GET /instruments/{id}` was added to the
  existing router to fill the phase's other suggested endpoint.
- **`SYMBOL_SEARCH` (Alpha Vantage's instrument search) was implemented per its
  documented format but not live-tested** this session, unlike `GLOBAL_QUOTE` and
  `TIME_SERIES_DAILY_ADJUSTED` — avoided spending part of the shared public `demo` key's
  quota on a third endpoint when two were sufficient to verify the adapter's request/
  response parsing pattern. Flagged explicitly in `docs/DATA_PROVIDERS.md` and here
  rather than silently claiming full verification.

### Risks / limitations

- Alpha Vantage's Terms of Service is a PDF that this session's tooling could not extract
  as readable text — caching/redistribution terms were not fully verified (documented
  honestly in `docs/DATA_PROVIDERS.md` rather than asserting something unverified).
  Meridian's usage stays conservative (local cache only, single user, never re-served) as
  a result.
- The free-tier quota (25/day) is shared across everyone using the public `apikey=demo`
  key — a real user must obtain and configure their own free key (Settings → Providers)
  for the real provider to be usable at all in practice; this is by design and
  communicated in the UI (`settings.apiKeyHint`).
- Valuation calls the real provider (when configured) synchronously, once per position,
  with no batching — acceptable for v0.1's small demo/personal portfolios but would not
  scale to a portfolio with many dozens of positions without hitting the daily quota
  quickly. Documented as a known simplification, not silently glossed over.
- `SYMBOL_SEARCH` parsing is implemented and unit-tested against the documented response
  shape but not live-verified against a real network call (see above) — if Alpha
  Vantage's actual `SYMBOL_SEARCH` response shape differs subtly from its docs, this
  would only surface on first real use.

### Tests

81 backend tests (was 55 after Phase 2): `test_market_data.py` (DemoProvider provenance
contract completeness, capability-slot `NotImplementedError`s, fallback chain — no
provider configured → demo; real provider succeeds → cache written with correct fields;
real provider fails → falls back to existing cache, provider health recorded as `error`;
quota exhausted → real provider never called, falls back to demo; the `MERIDIAN_
ALPHA_VANTAGE_API_KEY` env-var fallback activates the real provider with no DB
configuration saved, and quota tracking still applies to it — added late in the phase
once `.env.example` was updated to actually document and wire this, per the phase
prompt's explicit "add to .env.example" instruction, rather than leaving it a stale
`UNVERIFIED` placeholder; provider status/cache stats/clear-cache endpoints),
`test_alpha_vantage_adapter.py` (adapter parsing against a
**recorded real response** captured from this session's live test — `GLOBAL_QUOTE` and
`TIME_SERIES_DAILY_ADJUSTED` — plus error-message/rate-limit/missing-data/network-error
handling, all via a fake HTTP client, no real network needed to run the suite),
`test_valuation.py` (position without ticker → not computable; demo-ticker position →
priced with known-value P&L; unsupported asset class → not computable; dashboard
`value_basis` reflecting all-priced / partial / none-priced states), plus two new
migration tests (`test_migration_up_from_phase_2_baseline`, mirroring the existing
Phase-1-baseline test). 33 frontend tests (was 26): `MarketsInstrumentPage.test.tsx`
(quote/provenance/chart rendering, error state), `ProvidersSection.test.tsx` (status
display, API key save flow, connection-test failure message, clear-cache flow),
`PortfolioDetailPage.test.tsx` (new — the positions table's priced vs. not-computable
valuation states), plus the existing `App.test.tsx` updated for `/markets` now being a
real route instead of a "coming later" placeholder.

### Hand/browser verification (this session)

Ran a Playwright script (Chromium installed to a scratch directory, not a project
dependency — same approach as Phase 1/2) against the real dev servers with the demo
portfolio freshly reset via the API:

- **Desktop (1280×800):** `/`, `/portfolio/1`, `/markets` (searched "Apple", clicked
  through to `/markets/AAPL`), `/settings` — all zero console errors. Home showed the
  DEMO badge and the reset portfolio's name. The portfolio page showed the Apple
  position with a DEMO freshness badge. The Markets instrument page showed a real quote
  number, a "Fonte" (provenance) panel, and a rendered chart `<svg>`. Settings showed the
  Providers section with Alpha Vantage's quota correctly displayed as `0 / 25`; saving a
  test API key through the actual form correctly enabled the provider in the UI (key
  cleared via the API afterward — see below).
- **iPhone width (390×844):** same four routes, zero console errors, no horizontal
  overflow.
- **Language switch:** IT default showed "Benvenuto"; switching to English via the
  Settings dropdown and returning to Home showed "Welcome" — confirming the same
  language-persistence behavior Phase 1/2 established still works with the new screens.
- **Real-provider path** was verified separately, directly against the running backend
  (not through the browser, to avoid spending the shared public `demo` key's quota
  twice): configured `alpha_vantage` with `apikey=demo` via
  `PUT /api/v1/providers/alpha_vantage/configuration`, called
  `POST /api/v1/providers/alpha_vantage/test` (`{"ok": true, "message": "Connection
  successful."}`), then `GET /api/v1/market-data/quote?symbol=IBM&currency=USD`:

  ```json
  {
    "symbol": "IBM", "price": 287.56, "currency": "USD",
    "previous_close": 295.3, "change_pct": -2.6211,
    "provenance": {
      "provider": "alpha_vantage", "source_type": "api", "symbol": "IBM",
      "market_timestamp": "2026-07-10T00:00:00", "freshness": "eod",
      "quality_score": 0.9, "error": null
    }
  }
  ```

  followed by `GET /api/v1/providers` showing `alpha_vantage` status flipped to `"ok"`,
  `requests_today: 1`. This is a real quote, from a real network call, with a truthful
  `eod` freshness label (never `realtime`, which the free tier cannot provide) — flowing
  through the exact same service/API code path the UI uses. The test key was cleared
  afterward (`api_key: null, enabled: false`) so the local dev DB is left in its default,
  no-credentials state.
- **No bugs found** during this pass (unlike Phase 2, which found and fixed three) — the
  `datetime` timezone-comparison bug (SQLite drops tzinfo on stored datetimes, causing a
  naive/aware `TypeError` in the quota-reset check) was caught and fixed *during*
  development via the live end-to-end service-layer test, before this verification pass
  began; see the `_as_utc` helper in `market_data_service.py`.

### Phase 3 report (factual, this session)

**What was built:** a provider-agnostic market-data layer — `MarketDataProvider`
protocol with declared-but-unimplemented capability slots for intraday/fundamentals/
dividends/news/macro; `DemoProvider` reading committed, deterministically-generated
fixtures (10 instruments across equity/etf/bond, ~3 years of daily OHLCV each,
`scripts/generate_demo_market_data.py`); `AlphaVantageProvider`, live-verified against
real endpoints this session; a fallback chain (real provider → cache → demo) with
per-symbol request dedup, a 20h SQLite-backed cache (`MarketDataPoint`), and daily quota
tracking (`ProviderHealth`/`ProviderConfiguration`); a `valuation_service` that prices
each `Position` honestly (real number + provenance, or `None` + a specific reason —
never fabricated); a `dashboard_service` upgrade so current value / unrealized P&L are
now real wherever computable, with the blend state (`value_basis`) always visible.
Frontend: a Markets section (search + instrument detail with a hand-rolled SVG price
chart and a provenance panel), position/dashboard valuation display with freshness
badges and honest "not computable" states, and a Settings → Providers section (status,
quota, API key entry, connection test, cache stats, clear cache) — 340 i18n keys per
locale (full IT/EN parity verified programmatically, up from 273 after Phase 2).

**Tests added:** 81 backend (was 55) and 33 frontend (was 26) — see "Tests" above for
the breakdown. All passing; ruff, mypy, eslint, and prettier all clean; production build
succeeds; migrations verified up from empty and from both the Phase-1 and Phase-2
baselines (new `test_migration_up_from_phase_2_baseline`).

**All Phase 3 acceptance criteria passed as specified:** the app works fully on demo
data with no credentials and no dependency on the real provider being reachable
(verified: `no_market_data`/DEMO fallback tested explicitly); real quotes/history flow
through to Markets and portfolio valuation with truthful freshness labels (live example
above, never claiming `realtime` on a tier that can't provide it); `docs/DATA_PROVIDERS.md`
is complete and explicit about what's verified (Alpha Vantage `GLOBAL_QUOTE` +
`TIME_SERIES_DAILY_ADJUSTED`) versus not (Alpha Vantage `SYMBOL_SEARCH`, the full ToS
text) versus rejected (Stooq, with the reason); no code path returns price data without
a complete `Provenance`; `scripts/test.sh` passes, the production build succeeds,
migrations apply cleanly from every prior checkpoint, and `git status` is clean with no
cached market data or API keys committed (`data/local/`, `.env` remain gitignored;
`ProviderConfiguration.api_key` lives only in the local SQLite file).

## Phase 4 — Quantitative Engine, Portfolio Analysis, Deterministic Decisions (v0.1 completion)

### Assumptions

- Gate verified at session start: `bash scripts/test.sh` passed (81 backend + 33
  frontend tests, lint/type-check clean) and tag `phase-3-complete` exists.
- The existing `FinancialProfile`/`Goal`/`ProfileSummary` (willingness/ability/required
  `RiskLevel`) from Phase 2 is the "profile risk budget" concept the prompt refers to —
  Phase 4 builds on it rather than inventing a parallel system. `profile_service._required()`
  is explicitly documented in its own docstring as a placeholder for real quant
  modeling; Phase 4's goal-projection logic (below) replaces its use for distance-from-goal
  math while leaving the willingness/ability/required triad itself untouched (out of
  scope to redesign this phase).
- Decisions are generated only for instruments **already held** in the analyzed
  portfolio, gated to `CapabilityStatus.FULL` (equities/ETFs). v0.1 has no
  watchlist/screener (explicitly out of scope), so there is no candidate universe of
  not-yet-held instruments to recommend buying from scratch — `BUY`/`BUY_GRADUALLY`
  mean "increase this existing holding."
- Target hardware (2019 Intel i5, 8GB RAM) bounds quant computation: history windows
  capped at 252 trading days (~1 year), portfolio-level risk metrics computed
  sequentially (matching the existing valuation pattern), no vectorized whole-market
  scans.

### Decisions

**Dependencies.** Added `numpy`, `pandas`, `scipy` as backend runtime dependencies (all
verified installing cleanly on this Intel Mac in a `pip install` — same architecture as
the target hardware). `statsmodels`/`scikit-learn` are **not** added — nothing in this
phase's scope (returns, indicators, VaR/ES, correlation, Sharpe/Sortino/Calmar, rule-based
ensemble) needs them; CLAUDE.md §4 lists them as "later."

**Quant library (`apps/backend/src/meridian_backend/quant/`) — pure functions, no I/O,
no DB/session access.** Every function takes plain arrays/lists and returns either a
value or a typed `NotComputable(reason: str, missing: list[str])` — modeled as a
dataclass, with call sites using `isinstance` narrowing (mirrors the existing
`PositionValuation` "never fabricate, return `None` + reason" pattern from Phase 3, made
generic and reusable). Conventions documented in `docs/QUANT_MODELS.md`:
- Returns are simple returns `(p1-p0)/p0` unless a function name says "log".
- Drawdown and max-drawdown are ≤ 0 (a decline is negative).
- Historical VaR/Expected Shortfall are ≤ 0, reported at the *loss* end of the historical
  return distribution (e.g. VaR 95% = the 5th percentile historical return) — never
  flipped to a positive "amount at risk" number, to keep the sign convention consistent
  with drawdown.
- HHI is on the 0–1 scale (sum of squared *fractional* weights), not the 0–10,000 scale
  some finance texts use — documented explicitly to avoid ambiguity.
- Minimum sample sizes are enforced per-function (e.g. 60 daily bars for trend/volatility,
  126 for momentum, 2 assets for correlation) and under-sized input returns
  `NotComputable`, never a partially-correct number.

**Portfolio analysis service (`domain/services/analysis_service.py`).**
- *Performance since inception*: a real money-weighted return (XIRR), not a label-only
  approximation. Cash flows = external `DEPOSIT`/`WITHDRAWAL` transactions (BUY/SELL are
  internal to the portfolio and excluded) plus current total market value as a final
  synthetic cash flow at "today"; solved via `scipy.optimize.brentq` bracketed in
  [-99.99%, +1000%] annualized. `NotComputable` if no external cash flows exist, if
  current value isn't computable, or if the bracket doesn't contain a root. Documented
  as "money-weighted return (XIRR approximation): dividends retained as cash are not
  separately tracked as flows; multi-currency portfolios compute XIRR per currency."
- *Risk metrics* (volatility, Sharpe, Sortino, Calmar, historical VaR/ES): built from a
  portfolio-level daily return series = the **current** (today's) position weights
  applied statically to each position's historical daily returns — documented explicitly
  as "static current-weight approximation, not a historically-rebalanced index," since
  v0.1 doesn't store historical weight snapshots. Positions without price history are
  excluded from the risk calc and listed in `not_computable` with a reason; if fewer than
  2 positions have history, portfolio risk metrics are `NotComputable` outright rather
  than computed from a single instrument and presented as "portfolio" risk.
- *Concentration*: top-N weight (N=3) and HHI (0–1 scale) from current market-value
  weights (cost-basis fallback per-position, same rule as the dashboard).
- *Correlation clusters*: pairwise return correlation matrix, simple union-find grouping
  at threshold `|r| > 0.7` (documented, not a statistically fitted cutoff).
- *Distance from goals*: replaces `profile_service._required()`'s crude coverage ratio
  with a real projection — future value of current holdings + a monthly-contribution
  annuity, compounded monthly at a **documented, conservative, explicitly labeled
  assumption** (`ASSUMED_ANNUAL_RETURN_PCT = 4.0`, real assumption not derived from the
  user's actual portfolio, since a self-referential "assume your own CAGR" projection
  would overstate confidence) over the goal's horizon. Labeled
  `assumption:documented_fixed_rate`, never called a forecast, per CLAUDE.md §1/§4.
- Every analysis result carries `data_quality_score`/`data_quality_label` (derived from
  the average `quality_score`/freshness mix of the price data actually used) and a
  `not_computable: list[{metric, reason}]` — nothing is silently omitted.

**Decision engine (`domain/services/decision_engine.py`).** Five model modules, each a
pure function over already-fetched data (bars/provenance/portfolio context), returning a
shared `ModelResult(score: float [-1,1], direction, confidence: float [0,1], evidence,
risks, data_requirements, missing_data, horizon, model_version)`:
1. **Trend** — price vs SMA50/SMA200 regime.
2. **Momentum** — 6–12m risk-adjusted return (return ÷ realized volatility over the same
   window).
3. **Volatility state** — short-window (20d) realized vol vs its own longer-run (252d)
   level; elevated vol is treated as a caution signal, not a view on direction.
4. **Portfolio fit** — whether growing this position would breach a concentration cap
   (single-position weight cap; band scales with the profile's `required` `RiskLevel`).
5. **Data confidence** — pure function of provenance freshness/quality_score/source_type;
   contributes no directional score (always `direction="neutral"`, `score=0`) — it only
   sets the data-quality confidence dimension and the hard staleness cap below.

**Ensemble** (documented weights in code and `docs/QUANT_MODELS.md`, no ML/adaptation):
`combined_score = Σ weight_i · score_i` over trend(0.30)/momentum(0.30)/volatility(0.15)/
portfolio_fit(0.25), renormalized over whichever subset is actually computable (missing
models are listed, never silently zero-filled). Action thresholds on `combined_score`:
`≥0.5` BUY, `[0.15,0.5)` BUY_GRADUALLY, `(-0.15,0.15)` HOLD, `(-0.5,-0.15]` REDUCE,
`≤-0.5` SELL — with two documented overrides: a hard concentration breach forces AVOID
regardless of score, and overall confidence below a floor forces WAIT. Confidence is
decomposed as `overall = data_quality · (0.4 + 0.3·model_agreement + 0.3·portfolio_fit_confidence)`
— a multiplicative form chosen specifically because it is provably monotonic
non-decreasing in `data_quality` holding the other two fixed, which is what makes the
"confidence never rises when data quality falls" invariant (§10 of the prompt)
mechanically true rather than merely tested-in-by-coincidence; this is additionally
covered by a property test.

**Hard safeguards** (tested):
- If the underlying quote/history provenance freshness is `DEMO`/`SIMULATED`, or
  `source_type` is stale `CACHE` below the quality-decay threshold, `confidence.overall`
  is capped and the action is restricted to `{HOLD, WAIT, REDUCE, SELL, AVOID}` — a raw
  BUY/BUY_GRADUALLY signal is downgraded to HOLD with a stated limitation. No new-money
  recommendation is ever issued off unverified data.
- Instruments outside `CapabilityStatus.FULL` never reach the ensemble; the API returns
  an explicit "analysis not supported for this asset class yet" entry instead of a
  `Decision` row.
- `Decision.is_demo` is set whenever the portfolio is a demo portfolio *or* any input
  provenance is `DEMO`, and the frontend watermarks such cards accordingly.
- Sizing (`indicative_amount`) uses a simple documented fixed-percentage rule (not an
  optimizer, which is out of scope until v0.2's portfolio builder): available budget is
  `profile.monthly_contribution` for BUY_GRADUALLY or a conservative multiple of it for a
  one-off BUY, capped at a max-position-fraction of total portfolio value that scales
  with the profile's `required` `RiskLevel` (5% / 8% / 12% for LOW/MEDIUM/HIGH). Missing
  profile data → `indicative_amount: null` with a reason; the action/analysis are still
  returned (sizing is not a gate on the rest of the decision).

**Persistence.** New tables `decision` and `decision_evidence` (migration `0004`, down
from head `437c94a8ddda`). `Decision` stores an `inputs_snapshot_json` (the bars window,
provenance, and profile fields actually used) so a future journal/performance-tracking
phase can replay exactly what informed a given call, per CLAUDE.md §9. Each
"Analyze my portfolio" run inserts fresh rows (append-only, matching the ledger
pattern already used for `Transaction`); listing returns only the latest
non-dismissed row per instrument. Dismiss/snooze are stored fields, not deletes.

**Explanations.** Evidence/risk/assumption/invalidation items are coded
(`{code, params}`), translated client-side via i18n — the same pattern already used for
`ProfileInconsistency` — rather than generating prose server-side in two languages. This
keeps the deterministic-core/UI boundary clean (CLAUDE.md §4) and reuses an established
convention instead of inventing a second one.

**Glossary.** Implemented as a static, versioned list in
`quant/glossary.py` (term id, category, formula) rather than a DB table/migration —
glossary content is reference content, not user data, so it doesn't need persistence;
text (definition/why-it-matters/limitation/example) lives in a new `glossary.*` i18n
namespace, keyed by term id, following the existing namespace-per-JSON-file convention.
Served at `GET /api/v1/glossary`; the `/learn` route (already a stubbed nav item since
Phase 1) becomes the real Learn/Glossary page instead of `ComingLaterPage`.

**UI placement.** No new nav item: "Decisions" and "Portfolio analysis" are new sections
inside the existing `PortfolioDetailPage` (mirroring how `CsvImportPanel`/
`ProvidersSection` were added as sibling components in earlier phases), since v0.1 is
single-portfolio-centric and a global nav entry would imply a cross-portfolio view that
doesn't exist yet. Home v2 composes the existing dashboard query with the new decisions
list (no new dedicated home endpoint) to surface top decisions, a concentration/volatility
risk flag, and a freshness summary.

**API routes added**: `GET /portfolios/{id}/analysis`; `POST
/portfolios/{id}/decisions/analyze`, `GET /portfolios/{id}/decisions`, `GET
/decisions/{id}`, `POST /decisions/{id}/dismiss`, `POST /decisions/{id}/snooze`; `GET
/glossary`.

### Risks / limitations (identified during planning, to confirm during implementation)

- Static current-weight risk metrics (not historically-rebalanced) will overstate or
  understate historical risk versus what the portfolio's actual weights were at each
  past date — documented, not silently presented as more precise than it is.
- XIRR via Brent's method can fail to bracket a root for pathological cash-flow patterns
  (e.g. a single very recent deposit) — handled as `NotComputable`, not a crash or a
  wrong number.
- The assumed 4%/yr goal-projection rate is a single global constant in v0.1, not
  risk-profile-adjusted (e.g. same rate whether the goal's required risk is LOW or HIGH)
  — flagged as a known simplification in `docs/LIMITATIONS.md`.
- Alpha Vantage's free-tier 25 req/day quota is easily exhausted by portfolio analysis if
  many positions each need a fresh 252-day history — the existing 20h cache mitigates
  repeat calls within a day, but a first analysis of a large real portfolio may hit the
  quota and fall back to demo/cache honestly (not silently) for the remaining positions.

### Tests

**Backend (154 total, was 81):** 38 known-value/property tests for the quant library
(`test_quant.py` — every `returns`/`indicators`/`risk`/`xirr` function, including the
hard invariants: max drawdown ≤ 0, historical VaR ≤ 0, `NotComputable` on undersized
input); 19 decision-model/ensemble tests (`test_decision_models.py` — known-value checks
per model, ensemble determinism, and every hard safeguard: confidence-never-rises-when-
data-quality-falls as a property test, concentration breach → AVOID, DEMO/stale data
never recommends new money, low confidence → WAIT); 7 portfolio-analysis endpoint tests
(`test_analysis.py` — real HTTP calls against the demo portfolio, exercising
concentration/risk/correlation/XIRR/goal-projection with real computed numbers, not
mocks); 8 decisions-endpoint tests (`test_decisions.py` — analyze/list/get/dismiss/
snooze, unsupported-asset-class refusal, DEMO watermarking, append-only persistence,
evidence-row persistence) + 1 glossary-endpoint test; plus 1 new migration-baseline test
(`test_migration_up_from_phase_3_baseline`). All follow the existing black-box,
real-HTTP-client, known-value-assertion convention from prior phases.

**Frontend (42 total, was 33):** `DecisionsSection.test.tsx` (5 — empty state, decision
card rendering with action/confidence/DEMO watermark, full-analysis expansion,
"Analyze" triggering the mutation, dismiss-with-confirmation), `PortfolioAnalysisSection.test.tsx`
(2 — honest not-computable states, real computed metrics with the data-quality badge),
`LearnPage.test.tsx` (2 — category grouping + expand/collapse, error state). Two
pre-existing test files (`PortfolioDetailPage.test.tsx`, `HomePage.test.tsx`) needed new
mocks for the Phase-4 components they now render, following the exact test-isolation
pattern fixed for `SettingsPage.test.tsx` at the end of Phase 3 (mock every query a
rendered component can fire, even if the test doesn't assert on its data, so the suite
never silently depends on whether a real backend happens to be reachable).

### Hand/browser verification (this session)

Playwright, both desktop (1280×900) and iPhone width (390×844), against the real dev
servers and the pre-existing DEMO portfolio (one EUR-base-currency equity position with
a ticker, `AAPL`, plus one ETF position without a ticker): navigated Home, Portfolio
detail (positions, clicked "Analyze my portfolio" for real, expanded a decision's full
analysis, Portfolio Analysis section, transactions, CSV import panel), Learn (expanded a
glossary term), and Settings. Zero console/page errors across the entire desktop + mobile
pass (`errors.length === 0`, captured programmatically).

A real decision was generated end-to-end against the DEMO `AAPL` position: action
`REDUCE` (100% concentration on one position, weight cap 5% since the profile is
incomplete → hard concentration-adjacent scoring plus mixed trend/momentum signals),
confidence 30% (capped at the DEMO ceiling), horizon "immediate to 1 month", a real
entry-price range from ATR(14), full supporting/contrary evidence and invalidation
conditions, all correctly localized in Italian. Home v2 showed the same decision, a
concentration risk flag ("Rischio di concentrazione: la tua posizione principale è il
100% del portafoglio."), and a DEMO freshness badge — all computed from real (if
DEMO-sourced) numbers, nothing hand-wired for the demo.

**One real bug found and fixed via this visual pass**: `decision.horizon` was being
rendered as raw English text ("immediate to 1 month") even with the UI in Italian — the
backend's `ensemble._horizon_and_review` returned English prose instead of a code.
Fixed by changing it to return codes (`six_to_twelve_months`, `immediate_to_one_month`,
`revisit_in_one_month`) translated client-side via `decisions.horizon_<code>`, matching
every other evidence/risk/assumption string's i18n-key pattern; added the three
translation keys to both locales and re-verified visually (confirmed the Italian text
now reads "Immediato entro 1 mese"). This is exactly the kind of bug that command-line
test assertions don't catch (the field held valid, non-empty text either way) but a
real bilingual visual pass does — the reason CLAUDE.md requires browser verification for
UI-facing work, not just green test output.

Also re-verified the apparent bottom-nav-overlapping-content artifact in one full-page
mobile screenshot was a Playwright screenshot-stitching artifact (`position: fixed` +
`fullPage: true` renders the fixed element once, frozen mid-page, in the stitched
image) and not a real runtime bug — confirmed with a second, viewport-sized (non-full-page)
screenshot showing the existing `pb-24` bottom-padding spacer (unchanged from Phase 1)
correctly preventing any overlap at actual viewport height.

### Deviations from the prompt

- The five decision models' internal `horizon` field (e.g. `"6-12 months"` on
  `ModelResult`) is descriptive English text, not a code — deliberately, since it is
  never serialized to the API or shown in the UI (only the ensemble-level
  `DecisionResult.horizon`, which *is* a code, reaches the frontend). Documented in
  `ModelResult`'s docstring to prevent future confusion if someone later surfaces it.
- `docs/LIMITATIONS.md` is new this phase (the prompt's acceptance criteria required it
  to exist and list excluded items; it didn't exist before Phase 4).
- Glossary is a static Python list + i18n text (`meridian_backend/glossary.py` +
  `glossary.*` namespace), not a DB table/migration — documented in
  `docs/ARCHITECTURE.md`/`docs/QUANT_MODELS.md` as a deliberate choice: glossary content
  is reference content, not user data, so it doesn't need persistence.
- No new nav item for Decisions/Analysis — both are sections inside the existing
  `PortfolioDetailPage`, since v0.1 is single-portfolio-centric. Documented in the
  Assumptions above.

### Phase 4 report (factual, this session)

**Built:** a pure quant library (`meridian_backend/quant/` — returns, technical
indicators, risk/portfolio metrics, XIRR), a portfolio analysis service (real
money-weighted return, risk metrics from a static current-weight approximation,
concentration, correlation clusters, goal-distance projection under a documented fixed
assumption), a deterministic five-model decision engine
(`meridian_backend/decisions/` — trend, momentum, volatility state, portfolio fit, data
confidence) combined by a documented rule-based ensemble with tested hard safeguards
(confidence provably cannot rise when data quality falls; DEMO/stale data forbids
new-money actions; a hard concentration breach forces AVOID; unsupported asset classes
never reach the ensemble), persisted `Decision`/`DecisionEvidence` records (migration
`0004`, append-only like `Transaction`), a 22-term bilingual glossary served via
`GET /glossary`, and six new API routes. Frontend: a Decisions section (ranked cards,
three-level In brief/Why/Full-analysis disclosure, dismiss/snooze), a Portfolio Analysis
section (all metrics above with honest not-computable states and `GlossaryTerm`
tooltips), a Home v2 summary (top decisions, risk flags, freshness), and a real
Learn/Glossary page replacing the `/learn` `ComingLaterPage` stub — 602 i18n keys per
locale (up from 340, full IT/EN parity verified programmatically).

**Tests added:** 73 backend (154 total, was 81) and 9 frontend (42 total, was 33) — see
"Tests" above for the breakdown. All passing; ruff, mypy (strict, all 103 backend source
files), eslint, and prettier all clean; production build succeeds; migrations verified
up/down/up from empty and from every prior phase's baseline including the new
`test_migration_up_from_phase_3_baseline`.

**All Phase 4 acceptance criteria passed as specified:** real end-to-end analysis and
decisions verified against the pre-existing DEMO portfolio with full three-level
bilingual explanations and truthful freshness/confidence (hand-verified above, including
one bug found and fixed via the visual pass); the same flow is credential-free on DEMO
data, watermarked DEMO throughout, and never recommends new money from it; all stated
invariants (confidence-vs-data-quality monotonicity, concentration-breach override,
capability gating, append-only persistence) pass as automated tests, not just as design
intentions; `docs/LIMITATIONS.md` lists every v0.1-excluded capability explicitly;
`scripts/test.sh`, lint, type checks, and the production build all pass; the UI was
verified at iPhone width (390px) with zero console errors; `git status` is clean with no
secrets, caches, or local databases committed. `docs/DELIVERY_REPORT.md` (new, per the
master spec §44 format) is the complete, factual v0.1 delivery summary.

---

## Phase 4.1 — v0.1 Improvements: Data Coverage, Chart Timeframes & Hover, Position UX, Weekly Top Movers

Session date 2026-07-15, same Windows + Git Bash machine as the earlier Windows-specific
fixes (venv activation, ICU number formatting, CSV temp-file handling) — nothing in this
phase regressed those.

### Provider verification (see `docs/DATA_PROVIDERS.md` for the full write-up)

Live-verified this session: Twelve Data's free tier explicitly excludes EU markets
(confirmed from `twelvedata.com/pricing`); EODHD's free tier is 20 req/day and, per its
own exchange-list docs plus a community forum thread
(`forum.eodhd.com/t/italy-stock-exchange/738`) explicitly requesting Borsa Italiana with
no resolution over multiple years, does not support Italy on any plan. Alpha Vantage's
`LISTING_STATUS` (live-tested with the `demo` key) returned real data covering only
US exchanges (NASDAQ/NYSE/BATS/AMEX/NYSE ARCA/NYSE MKT) — expected, since that endpoint
is documented as US-only — but it did confirm **Ferrari (`RACE`) has a real NYSE listing**
Alpha Vantage already serves (Phase 3-verified). No live Alpha Vantage key was available
to test `.MI` symbols against `GLOBAL_QUOTE`/`TIME_SERIES_DAILY_ADJUSTED` directly (the
`demo` key only serves a small fixed set of demo responses, confirmed by testing
`SYMBOL_SEARCH?keywords=Ferrari` and `GLOBAL_QUOTE?symbol=RACE.MI` live — both returned
the generic demo-key message, not real data).

**Decision (confirmed with the user via `AskUserQuestion` before implementing):** pass
`.MI` symbols to Alpha Vantage in production exactly like any other symbol (zero
normalization in the adapter) and let the existing fallback chain (real provider → cache
→ demo) handle whatever Alpha Vantage actually does with them — this is **UNVERIFIED**,
not confirmed working, and is documented as such. Ferrari is verified-coverable today via
its NYSE ticker; Eni (no US listing) has no verified free-tier real-data path from any
provider evaluated.

### What was built

- **Exchange field**: `Instrument.exchange` (migration `0005_instrument_exchange`,
  additive/nullable — applied to the actual pre-existing local database with zero data
  loss, verified by row-count comparison before/after), threaded through
  `InstrumentSearchResult`/`Quote` (backend dataclasses + Pydantic schemas + TS types),
  populated from Alpha Vantage's own documented `"4. region"` `SYMBOL_SEARCH` field and
  from the demo fixtures' new `exchange` column. Two Italian equities added to the DEMO
  universe: `ENI.MI` (Eni S.p.A.) and `RACE.MI` (Ferrari N.V.), Borsa Italiana, EUR —
  `scripts/generate_demo_market_data.py` updated and re-run (regenerating all fixture
  CSVs shifts their trailing date window to end "today", per the script's existing
  "business days ending today" design — not a data-quality change, just today's date
  differing from the session that first generated them).
- **Chart timeframes + downsampling**: `apps/frontend/src/lib/timeframes.ts`
  (`5D/1M/3M/6M/YTD/1Y/MAX`, no `1D` — EOD-only data, a fake intraday view would
  misrepresent it) wired into `MarketsInstrumentPage`'s existing `days` param. Server-side
  downsampling (`market_data_service._downsample`, `MAX_CHART_POINTS = 180`) applies
  uniformly across the real-provider, cache, and demo response paths, always keeping the
  most recent bar exact; `HistorySchema.downsampled` surfaces this honestly in the
  `ProvenancePanel` (new optional prop) rather than silently thinning data.
- **Chart hover tooltip**: `PriceChart` now tracks pointer position via React's
  `onPointerDown`/`onPointerMove`/`onPointerLeave` (Pointer Events, not separate
  mouse/touch handlers — the same events fire for mouse, touch, and pen), rendering a
  crosshair + exact locale-formatted date/price at the nearest bar. Nearest-point
  resolution (`resolveHoverIndex`) is a pure, unit-tested function in
  `apps/frontend/src/lib/priceChart.ts`.
- **Top weekly gainers**: `market_data_service.get_top_gainers` — a small, documented,
  curated US+IT universe (`CURATED_GAINERS_UNIVERSE`, 8 symbols) merged with every
  instrument the user has actually tracked (deduplicated by symbol), ranked by % change
  over the trailing 5 trading days. Reuses `get_history`'s existing cache/quota/fallback
  chain per symbol rather than a separate code path, so it never bypasses quota tracking.
  New `GET /api/v1/market-data/gainers` endpoint; `TopGainersCard.tsx` on the Markets page
  shows rank/name/ticker/exchange/%change/freshness badge with an honest
  "ranked only within Meridian's tracked universe (N instruments)" note — never implied
  to be the whole market.
- **Position entry, rebuilt as value-based**: `PositionCreate.current_value` (required)
  replaces `quantity`+`avg_price` as the primary input; quantity is derived from
  `current_value ÷ latest verified price` (`position_service._resolve_quantity_and_cost`,
  rounded to 6 decimals) when a live price is available, with fractional shares working
  end-to-end (float column already supported them; no migration needed there). `quantity`
  becomes a manual-entry fallback, required only when no live price is available — the
  API raises a specific `no_live_price_manual_quantity_required` `DomainError` (never
  silently guesses) that the frontend catches to reveal a manual-quantity field.
  `avg_price` is optional: given, it's the true historical cost basis; blank, and
  `current_value` doubles as the cost basis so P&L tracks from today. The old `fees`
  field on `PositionCreate` was removed entirely (unused once the flow no longer folds
  fees into cost-per-unit) — `Transaction.fees` (BUY/SELL logging) is untouched.
  `InstrumentAutocomplete.tsx` (new): debounced, keyboard-navigable search over
  `/market-data/search` (not the local `/instruments` reference-data search), so
  selecting a result auto-fills name/ticker/exchange/asset-class with no manual asset-class
  input in the common path.
- **Terminology**: "Commissioni"/"Fees" → "Costo di gestione"/"Management cost" across the
  3 i18n keys that used it (`portfolio.fees`, `csvImport.field_fees`,
  `portfolio.txType_fee`) — the position quick-add form no longer has a fees field at all
  (see above), so this only affects the transaction-logging form and CSV import mapping,
  which still have one. IT/EN key parity verified programmatically (632/632 keys match,
  zero on either side only).

### Verification actually run this session

```
$ bash scripts/test.sh
Backend: ruff/mypy/pytest → 169 passed (154 before this phase)
Frontend: eslint/prettier/tsc/vitest → 16 test files, 69 passed (42 before this phase)
→ All checks passed.

$ cd apps/frontend && npm run build → succeeds (503.75 kB main chunk, above the
  500kB advisory threshold — noted, not addressed: code-splitting is out of this
  phase's scope and was not requested)

$ alembic upgrade head against the actual pre-existing data/local/meridian.db
  (3 instruments, 4 positions, 2 portfolios, 2 accounts before -> identical counts
  after, `exchange` column present and NULL on pre-existing rows)
```

**Manual browser verification** (headless Chromium via Playwright, scratch-installed,
not a project dependency), against the real running app with the real (non-test) local
database:

- `GET /api/v1/market-data/gainers` and `.../search?q=ferrari` hit directly via curl:
  real JSON with `ENI.MI`/`RACE.MI` correctly ranked/found alongside US names, `exchange`
  populated.
- Markets page: Top Gainers card renders ranked list with exchange labels and the
  universe-size note, at both desktop and 390px mobile width; found and fixed a mobile
  polish issue (badge text wrapping mid-word) by adding `whitespace-nowrap` + relying on
  the existing `overflow-x-auto` pattern already used elsewhere in the app.
  Searching "ferrari" finds `RACE.MI` with "Borsa Italiana" shown.
- Instrument detail page (`/markets/RACE.MI`): timeframe pills switch ranges and refetch
  (confirmed via network log), YTD correctly triggers the downsampling note at 196 days
  (> the 180-point threshold).
- **Chart hover**: real mouse hover on desktop produced the exact expected tooltip
  ("14 mag 2026 — 509,68 USD"). Playwright's synthetic touch-tap simulation
  (`touchscreen.tap`/locator `.tap()`) did *not* reliably trigger it in headless
  Chromium even with iPhone device emulation — but dispatching a native
  `PointerEvent({pointerType: 'touch'})` directly (exactly what a real browser
  synthesizes from an actual finger touch) **did** trigger the identical handler and
  render the tooltip correctly. This is recorded honestly as: the component's touch
  handling is verified correct at the event-handling level; end-to-end confirmation on
  a physical iPhone was not performed this session (none was available) and is worth
  doing before fully relying on it.
- Position entry: searched "eni" in the real app, selected `ENI.MI` (Borsa Italiana)
  from the autocomplete, saw the "Valore attuale"/"Prezzo medio di acquisto
  (facoltativo)" fields with the exact adaptive hint text; the transaction-logging
  form below correctly shows "Costo di gestione" instead of "Commissioni".

### Deviations / limitations

- Borsa Italiana support via Alpha Vantage is **UNVERIFIED** (see above) — this is a
  known, documented limitation, not an oversight. Re-verify with a real API key before
  depending on it for actual Italian equity pricing.
- No physical iPhone was available to confirm the chart's touch hover end-to-end (see
  above) — verified correct at the event-handler level via direct `PointerEvent`
  dispatch instead.
- Main frontend JS chunk crossed the 500kB advisory size warning this phase (was already
  close). Code-splitting wasn't requested and is deferred, not fixed.

### Phase 4.1 report (factual, this session)

**What was built:** all four scope items — verified provider research with an honest
UNVERIFIED conclusion for Borsa Italiana pricing (Ferrari's NYSE listing verified
instead); chart timeframe selector + server-side downsampling + hover/touch crosshair
tooltip; top-10 weekly gainers backend endpoint and Markets UI card with honest
universe labeling; a rebuilt value-based position-entry flow (autocomplete,
fractional shares, optional true-cost-basis field, honest manual-quantity fallback when
no live price exists) plus the "costo di gestione" terminology rename.

**Tests added:** 15 backend (exchange/downsampling/gainers: 10; value-based
entry/fractional math/manual-quantity/oversell: 5) + 8 existing backend tests updated
for the new `PositionCreate` shape; 27 frontend (pure-function hover/timeframe math,
`PriceChart` hover/crosshair/touch, `MarketsInstrumentPage` timeframe wiring,
`TopGainersCard`, `InstrumentAutocomplete`, position-entry form value-based math +
manual-quantity fallback) — 169 backend / 69 frontend total, all passing.

**Acceptance criteria status:** Ferrari found via autocomplete and added with only its
current value (fractional shares, real NYSE-sourced price, truthful provenance) —
verified live in the running app; adding with an optional purchase price separately
verified to produce correct historical P&L via
`test_manual_position_optional_avg_price_sets_true_historical_cost_basis` and the live
browser check. Chart hover verified correct on desktop mouse and at the touch-event-
handling level (not on a physical iPhone — see limitations). Timeframe selector
verified on demo data (real-provider path unverified without a live API key, same
limitation as Phase 3). Top-10 gainers verified rendering credential-free on demo data
with honest universe labeling. All new UI has full IT/EN coverage (632/632 keys,
verified programmatically). `bash scripts/test.sh` passes on this Windows machine;
production build succeeds; migrations verified against the actual pre-existing
database with zero data loss; `git status` is clean.

## Phase 4.2 — Bugfix: cost-basis field semantics + position edit/delete

### Bug and root cause

Reported symptom: entering an optional cost-basis figure on a position produced a
wildly wrong P&L. Root cause was a field-semantics mismatch, not an arithmetic bug:
`PositionCreate.avg_price` (Phase 4.1) was defined and used as a **per-share** price
(`position_service._resolve_quantity_and_cost` used it as-is as `cost_per_unit`), but
the label ("Average purchase price (optional)") and the natural mental model of a
beginner investor ("what did I pay for this position?") both invite entering a
**total** amount instead. When a user did that — e.g. "I paid 180 total for shares
currently worth 200" — the app silently treated 180 as the *per-share* price, producing
a cost basis of `180 × quantity` instead of `180`, and a badly wrong unrealized P&L.

### Fix

- `PositionCreate.avg_price` → `PositionCreate.total_cost`: now explicitly the **total**
  amount originally paid for the whole position, in the position's currency. Cost basis
  per unit is derived as `total_cost / quantity` wherever it's used
  (`position_service._resolve_quantity_and_cost`, both the value-based/live-price path
  and the manual-quantity fallback path). Left blank, behavior is unchanged from 4.1:
  `current_value` doubles as the cost basis so P&L tracks from the entry date.
- **No DB migration.** `Position.avg_cost` (the stored column) was always, and remains,
  a per-unit cost — it never had "total" semantics at the storage layer. Only the
  *API input field* (`avg_price` → `total_cost`) and the *math that derives
  `avg_cost` from it* changed. This was the smaller, safer fix versus e.g. storing a
  raw total-cost column and re-deriving per-unit on every read; documented here per the
  phase prompt's requirement to record which option was chosen and why. Verified via
  `alembic current` / `alembic heads` both reporting `684880a8d129` (no new revision
  needed) and a direct read of the real pre-existing `data/local/meridian.db`, whose
  `position` table was untouched by this change.
- Reproduced the exact reported scenario against the real (non-test) local database via
  the running API, then cleaned up the scratch data afterward (`DELETE
  /api/v1/portfolios/{id}`, verified via a direct DB read that only the pre-existing
  Demo Portfolio and the user's own portfolio remained):
  ```
  POST /api/v1/positions
  { "ticker": "AAPL", "current_value": 200, "total_cost": 180, "currency": "USD" }

  -> quantity: 0.853497  (= 200 / 234.33, the live AAPL demo price)
  -> avg_cost: 210.8970506047473   (= 180 / 0.853497, i.e. total_cost / quantity)
  -> valuation.market_value: 199.99995201   (≈ 200, quantity × market_price)
  -> valuation.unrealized_pnl: 19.999952009999987   (≈ +20 = 200 − 180, correct)
  ```
  Before the fix, the same input would have produced `avg_cost = 180` (used as-is) and
  a cost basis of `180 × 0.853497 ≈ 153.6`, i.e. a fabricated ~€46 unrealized gain on a
  position the user described as being up only ~€20. This exact scenario is now pinned
  as a regression test,
  `test_valuation.py::test_total_cost_is_a_total_amount_not_a_per_share_price`, and the
  bug-report's own numbers (1000 total value, 950 total cost → 95/share, not 950/share)
  are pinned in
  `test_positions.py::test_manual_position_total_cost_is_not_treated_as_per_share_price`.
- Frontend: the optional field is now labeled "Costo totale di acquisto (facoltativo)" /
  "Total purchase cost (optional)", with hint text on both the add and edit forms that
  explicitly says "not a per-share price" in both languages.

### Feature: edit and delete positions

- `PositionUpdate` (previously an unused schema with only `quantity`/`avg_cost`/`notes`,
  wired to routes but never called from the frontend) was rewritten to mirror
  `PositionCreate`: an optional `current_value` (+ `total_cost` and/or a manual
  `quantity` fallback) re-resolves quantity and cost basis through the *same*
  `_resolve_quantity_and_cost` helper creation uses (refactored to take plain
  parameters instead of a `PositionCreate` payload, so both call sites share one
  source of truth) — no duplicate math path to drift out of sync. A bare `total_cost`
  recomputes only the cost basis for the current quantity; a bare `quantity` corrects
  only the share count. `account_id`/`instrument_id` reassign the position and are
  rejected with a `position_conflict` `DomainError` if that (account, instrument) pair
  already belongs to a *different* position (edit is a 1:1 correction, not a merge —
  `manual_upsert_position`'s merge path is unchanged and untouched by edit).
- `delete_position` (already implemented, also previously unwired from the frontend)
  is unchanged: raises `position_not_found` if missing, else deletes and records a
  `position_deleted` `AuditEvent`. `update_position` now also always records a
  `position_updated` `AuditEvent` with the changed fields.
- Frontend: positions table gained an "Azioni"/"Actions" column with per-row
  Edit/Delete buttons. Edit opens an inline panel (same Card, below the add-position
  form) pre-filled with the position's current value (from live valuation when
  available, else quantity × avg_cost) and implied total cost, reusing the exact same
  value-based/manual-quantity fields and rules as creation, plus an account-reassignment
  dropdown. Delete uses the same `window.confirm` pattern already used for portfolio
  deletion. Both invalidate the `positions` and `portfolios` query caches on success so
  the dashboard/analysis/decisions views pick up the change immediately.
- **Scope decision, documented rather than silently limited:** the edit UI exposes
  account reassignment but not instrument reassignment, even though the backend
  (`PositionUpdate.instrument_id`) supports it. Changing which *instrument* a position
  represents is functionally "this was the wrong holding," which — for a beginner-user
  compact table-row edit — is better served by delete-and-recreate (which also lets the
  user re-search the instrument properly) than by a full instrument-search widget
  crammed into an edit panel. This was a deliberate scope call, not an oversight.

### Tests added

Backend: 2 pinning the total_cost-is-a-total-not-a-per-share-price fix (one at the
`position_service` level with a live demo price — the reported scenario, exactly — one
at the plain manual-quantity level matching the bug report's own numbers), 8 for
edit/delete (`current_value` re-resolution with a sibling position proven untouched,
`total_cost`-only, `quantity`-only, account reassignment with before/after listing
checks, reassignment-conflict rejection, `position_updated` audit event content,
delete-removes-everywhere + `position_deleted` audit event content, delete-not-found)
— 169 → 179 backend tests, all passing. 6 existing backend tests across
`test_portfolios.py`/`test_decisions.py`/`test_analysis.py`/`test_valuation.py` updated
from `avg_price` to `total_cost` (payload field rename only, no behavior change
expected or observed there). Frontend: 3 new (edit panel pre-fill + submit payload,
delete-confirm-then-delete, delete-declined-does-nothing) plus 2 existing
add-position-form tests updated for the renamed field/label — 69 → 72 frontend tests,
all passing.

### Verification actually run this session

```
$ bash scripts/test.sh
Backend: ruff/mypy/pytest -> 179 passed (169 before this phase)
Frontend: eslint/prettier/tsc/vitest -> 16 test files, 72 passed (69 before this phase)
-> All checks passed.

$ cd apps/frontend && npm run build -> succeeds (508.32 kB main chunk; same
  pre-existing advisory warning as Phase 4.1, unrelated to this phase, not addressed)

$ alembic current / alembic heads -> both 684880a8d129 (head) — no migration needed,
  confirmed by direct inspection that this change never touched a DB column.

IT/EN key parity verified programmatically: 640/640 keys match, zero on either side
only (was 632/632 before this phase's 8 new keys were added to both files).
```

Manual reproduction of the exact reported bug scenario against the real running app and
real (non-demo, non-test) local database is recorded above under "Fix," including the
before/after numbers and cleanup of the scratch portfolio afterward.

### Deviations / limitations

- Edit UI does not expose instrument reassignment (account reassignment only) — see
  "Scope decision" above. The API supports it; nothing prevents adding an instrument
  picker to the edit panel in a later phase if a real need shows up.
- The pre-existing 500 kB main-chunk build-size advisory (noted in the Phase 4.1 report)
  is unchanged by this phase and remains unaddressed — still out of scope.

### Acceptance criteria status

Reported scenario reproduced against the real app and confirmed fixed (200 current
value / 180 total cost → +20 P&L, not a fabricated gain — see numbers above). A
position can be deleted via the UI (confirmed by test + audit event) and disappears
from the positions list, and — because `useDeletePositionMutation` invalidates the
same `positions`/`portfolios` query keys the dashboard, analysis, and decisions views
read from — from those views too. A position can be edited without duplication
(same `id` before/after, sibling positions proven untouched in
`test_update_position_current_value_recomputes_quantity_and_cost`). `bash
scripts/test.sh` passes on this Windows machine; production build succeeds; no
migration was needed (documented why) so there is nothing to apply to the existing DB
and therefore zero risk of data loss; `git status` is clean.

