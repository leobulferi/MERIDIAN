# Troubleshooting

Practical fixes for problems actually encountered while building and running Meridian
on the target hardware (2019 MacBook Pro, Intel i5, 8GB RAM). If something isn't here,
check `data/local/run/backend.log` / `frontend.log` first — `scripts/start.sh` always
prints their paths.

## Setup / install

**`npm install` silently fails to install a native binding, or Vite/Rolldown errors on
start.** Rolldown-based Vite (v8+) requires Node ≥22.12.0; on an older Node (e.g.
22.11.0), npm silently skips the platform-specific native package instead of erroring.
`package.json` in this repo pins Vite to `^6.4.3` (not Rolldown-based) specifically to
avoid this — if you've manually bumped it, either pin back to 6.x or upgrade Node to
≥22.12.0.

**`pip install` / `npm install` fails with `ENOSPC` or "no space left on device."** This
is host disk pressure, not a project problem. Free space and retry:
`npm cache clean --force` and/or `pip cache purge` typically recover the most space.

**`mypy` fails with `Type statement is only supported in Python 3.12 and greater` inside
a third-party package's stub file (e.g. numpy).** `pyproject.toml`'s
`[tool.mypy] python_version` must match the actual interpreter running mypy (currently
3.13), not just the package's minimum supported version (`requires-python = ">=3.11"`)
— numpy 2.x's bundled stubs use PEP 695 syntax that needs 3.12+ to parse.

## Running the app

**`bash scripts/start.sh` says the backend didn't become ready in time.** Check
`data/local/run/backend.log`. The most common cause is a migration failure — run
`cd apps/backend && source .venv/bin/activate && alembic upgrade head` manually to see
the real error, or a port conflict on 8000 (`lsof -i :8000`).

**Port already in use.** `bash scripts/stop.sh` kills whatever `scripts/start.sh`
itself started (via the PID files in `data/local/run/`); it won't touch an unrelated
process already bound to 8000/5173 — find and stop that process manually
(`lsof -i :8000`, `lsof -i :5173`).

**Frontend loads but every API call fails (CORS or connection refused).** The frontend
always calls the backend on the same host it was loaded from, port 8000
(`apps/frontend/src/lib/api.ts`). If you're on `localhost:5173` but the backend is only
listening on a different interface, or `MERIDIAN_ALLOWED_ORIGINS` doesn't include the
origin you're using, requests will fail — check `.env`'s `MERIDIAN_ALLOWED_ORIGINS` and
that the backend log shows it actually started.

## Market data / providers

**Alpha Vantage quota exhausted (`Note` / rate-limit error in the provider health
status).** Free tier is 25 requests/day (see `docs/DATA_PROVIDERS.md`). Meridian falls
back to cache, then DEMO, automatically and honestly (never silently pretending a
DEMO/cached price is live). Wait for the daily reset (shown in Settings → Providers) or
use a paid-tier key.

**A position shows "not computable" for market value.** Either it has no ticker on
file (add one via CSV column mapping or the position form), or the symbol isn't known
to any configured provider/cache/DEMO universe — check Markets → search for the symbol
directly to see the exact error.

**"Analyze my portfolio" produces no decisions, or lists instruments as "not
analyzed."** Decisions only run for equities/ETFs (`CapabilityStatus.FULL`) held in the
portfolio's own base currency, with a resolvable ticker and at least 60 days of price
history. Everything else appears in the "not analyzed" list with a specific reason —
that's the intended honest-degradation behavior, not a bug.

## Tests / CI

**`bash scripts/test.sh` fails on the frontend suite only when the dev backend happens
to be running.** This was a real bug class found and fixed during Phase 3/4: any test
file whose component fires a query the test doesn't explicitly mock will, if a real
backend is reachable on `localhost:8000`, get a real response instead of the intended
pending/mocked state — which can add unexpected DOM elements or otherwise change
assertions. Fix: mock every `api.*` call a rendered component (including its child
components) can fire, even if the test doesn't assert on that data — see
`SettingsPage.test.tsx` / `PortfolioDetailPage.test.tsx` for the pattern (mock to
`new Promise(() => {})` when the test doesn't care about the result).

**Backend tests are slow or flaky around migrations.** `conftest.py`'s `migrated_db`
fixture always runs real `alembic upgrade head` against a fresh temp SQLite file per
test (never `create_all`) — if this is slow, it's proportional to the number of
migrations, not a leak; if it's flaky, check for a stale `data/local/*.db-journal` file
left by a crashed previous run.

## iPhone access

See `docs/IPHONE_ACCESS.md` for the full walkthrough. In short: both devices must be on
the same Wi-Fi network, the Mac's firewall must allow incoming connections on 8000/5173,
and monitoring only works while the Mac backend process is running — there is no cloud
component in v0.1 (see `docs/LIMITATIONS.md`).

## Resetting to a known-good state

- `bash scripts/reset_demo.sh` — deletes and recreates the DEMO portfolio from its
  committed seed.
- `bash scripts/backup.sh` — snapshots `data/local/meridian.db`.
- Deleting `data/local/meridian.db` entirely and re-running `scripts/start.sh` recreates
  a fresh, empty, fully-migrated database (all real user data is lost — back up first).
