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
