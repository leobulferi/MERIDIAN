# apps/backend

Meridian backend: FastAPI app, deterministic domain models, quant stack, provider adapters,
and database layer.

**Phase 1 status:** FastAPI app factory, SQLite via SQLModel + Alembic migrations, and
the `/api/v1/system/*` and `/api/v1/setup/settings` endpoints are real and tested. No
quant/decision logic yet — that begins in Phase 4 per `docs/ROADMAP.md`. See
`docs/ARCHITECTURE.md` for a current architecture snapshot.

## Layout

```
apps/backend/
├── pyproject.toml         # Ruff + mypy + pytest config, project metadata + dependencies
├── alembic.ini, alembic/  # migrations (env.py reads Settings.database_url at runtime)
├── src/meridian_backend/
│   ├── app.py, main.py      # FastAPI application factory + ASGI entrypoint
│   ├── config.py             # Pydantic Settings (MERIDIAN_* env vars, safe defaults)
│   ├── errors.py, logging.py  # error envelope + structlog config
│   ├── network.py               # LAN IP detection (for iPhone access diagnostics)
│   ├── domain/                    # SQLModel table models, Pydantic API schemas, repository
│   ├── db/                          # engine/session + Alembic migration-status helper
│   └── api/v1/                        # routers: system (health/diagnostics), setup (settings)
└── tests/                 # pytest suite (uses a temp SQLite DB per test, real migrations)
```

## Local development

From the repository root:

```bash
bash scripts/setup.sh   # creates apps/backend/.venv and installs dependencies
bash scripts/test.sh    # runs ruff, mypy, pytest for this package
bash scripts/start.sh   # applies migrations, starts uvicorn on :8000 (+ the frontend)
```

Or directly:

```bash
cd apps/backend
source .venv/bin/activate   # Windows: .venv/Scripts/activate
alembic upgrade head
uvicorn meridian_backend.main:app --reload --port 8000
ruff check .
mypy .
pytest
```
