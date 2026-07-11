"""Migration up-from-empty test: a brand-new SQLite file must reach a fully migrated
schema via `alembic upgrade head`, with no manual table creation."""

from sqlalchemy import create_engine, inspect


def test_migration_up_from_empty_creates_all_tables(migrated_db: str) -> None:
    engine = create_engine(migrated_db)
    table_names = set(inspect(engine).get_table_names())

    assert {"app_user", "user_settings", "audit_event"}.issubset(table_names)
