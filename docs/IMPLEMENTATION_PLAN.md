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
