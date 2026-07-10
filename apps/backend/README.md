# apps/backend

Meridian backend: FastAPI app, deterministic domain models, quant stack, provider adapters,
and database layer.

**Phase 0 status:** tooling only (Ruff, mypy, pytest configured; `meridian_backend` is an
empty placeholder package). No FastAPI application code yet — that begins in Phase 1 per
`docs/ROADMAP.md`.

## Layout

```
apps/backend/
├── pyproject.toml        # Ruff + mypy + pytest config, project metadata
├── src/meridian_backend/ # package source (src layout)
└── tests/                # pytest suite
```

## Local development

From the repository root:

```bash
bash scripts/setup.sh   # creates apps/backend/.venv and installs dependencies
bash scripts/test.sh    # runs ruff, mypy, pytest for this package
```

Or directly:

```bash
cd apps/backend
source .venv/bin/activate
ruff check .
mypy .
pytest
```
