# PHASE 0 — Environment, Repository, and Quality Foundation

Read `CLAUDE.md` first. It governs this session. Do not start Phase 1 work.

## Objective

Create the Meridian repository skeleton with Git, quality tooling, scripts, CI, and planning documents — everything later phases depend on. No product features yet.

## Scope

1. **Environment inspection** (do this first, record findings):
   - Current directory contents; installed versions of Python, Node, npm, git.
   - Verify Python ≥ 3.11 and Node ≥ 18 (LTS). If missing/incompatible, stop and tell the user the exact install command; do not proceed on guesses.
2. **Repository structure** per CLAUDE.md §4: `apps/backend`, `apps/frontend` (empty placeholders with README stubs are acceptable *only* in this phase), `packages/shared`, `data/demo`, `data/local/.gitkeep`, `docs`, `scripts`.
3. **Git**: `git init` (if needed), comprehensive `.gitignore` (Python, Node, macOS, `.env`, `data/local/`, databases, caches, uploads, build artifacts).
4. **Root files**: `README.md` (what Meridian is, v0.1 scope, quickstart placeholder), `LICENSE` (MIT unless user says otherwise), `CONTRIBUTING.md` (brief), `.env.example` (empty sections with comments for future variables).
5. **Backend tooling**: `apps/backend/pyproject.toml` with Ruff + mypy + pytest configuration; virtual environment via `scripts/setup.sh`; a trivial `tests/test_sanity.py`.
6. **Frontend tooling**: initialize Vite + React + TypeScript (strict) + ESLint + Prettier + Vitest in `apps/frontend`; a trivial passing test.
7. **Scripts** (executable, macOS bash/zsh compatible, idempotent):
   - `scripts/setup.sh` — verify Python/Node, create venv, install backend + frontend deps.
   - `scripts/start.sh` — start backend and frontend dev servers (can be minimal now; must not error).
   - `scripts/stop.sh`, `scripts/test.sh` (backend pytest + frontend vitest + lint + type check), `scripts/backup.sh` (copies `data/local` to a timestamped folder).
8. **GitHub Actions**: `.github/workflows/ci.yml` running backend lint/type/tests and frontend lint/type/tests/build on push and PR. It must pass on this repo's current state.
9. **Docs**: `docs/IMPLEMENTATION_PLAN.md` (phase log with assumptions/risks/decisions; add Phase 0 entry), `docs/GITHUB_SETUP.md` (manual remote add + push instructions; do NOT create/push a remote), `docs/SETUP_MAC.md` (setup on the target 2019 Intel MacBook).

## Out of scope

Any FastAPI app code, any React screens, database, i18n, design system, providers, quant logic.

## Files to create (minimum)

`.gitignore`, `.env.example`, `README.md`, `LICENSE`, `CONTRIBUTING.md`, `scripts/{setup,start,stop,test,backup}.sh`, `.github/workflows/ci.yml`, `apps/backend/pyproject.toml`, `apps/backend/tests/test_sanity.py`, `apps/frontend/` (Vite project), `docs/IMPLEMENTATION_PLAN.md`, `docs/GITHUB_SETUP.md`, `docs/SETUP_MAC.md`.

## Acceptance criteria (all must actually pass — show real output summaries)

- [ ] `bash scripts/setup.sh` completes without error on a clean checkout.
- [ ] `bash scripts/test.sh` passes (sanity tests, lint, type checks, both stacks).
- [ ] Frontend `npm run build` succeeds.
- [ ] `git status` clean; no secrets, no `data/local` contents, no `node_modules`/venv tracked.
- [ ] CI workflow YAML is valid and mirrors `scripts/test.sh`.
- [ ] Docs above exist and match reality.

## Commands to run before finishing

```bash
bash scripts/setup.sh
bash scripts/test.sh
cd apps/frontend && npm run build && cd ../..
git status
```

## Checkpoint

Commit in small logical steps; final commit message `phase-0: repository and quality foundation`; tag `phase-0-complete`. Append a short factual Phase 0 report (what was built, versions found, any deviations) to `docs/IMPLEMENTATION_PLAN.md`. Then stop and summarize for the user. Do not begin Phase 1.
