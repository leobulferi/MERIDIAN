from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.engine import Engine

BACKEND_DIR = Path(__file__).resolve().parents[3]


def get_alembic_config() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return cfg


class MigrationStatus(NamedTuple):
    current_revision: str | None
    head_revision: str | None
    up_to_date: bool


def get_migration_status(engine: Engine) -> MigrationStatus:
    script = ScriptDirectory.from_config(get_alembic_config())
    head_revision = script.get_current_head()
    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        current_revision = context.get_current_revision()
    return MigrationStatus(
        current_revision=current_revision,
        head_revision=head_revision,
        up_to_date=current_revision == head_revision,
    )
