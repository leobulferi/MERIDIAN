"""Migration up-from-empty test: a brand-new SQLite file must reach a fully migrated
schema via `alembic upgrade head`, with no manual table creation."""

from sqlalchemy import create_engine, inspect, text

PHASE_2_TABLES = {
    "financial_profile",
    "goal",
    "portfolio",
    "account",
    "instrument",
    "instrument_identifier",
    "position",
    "transaction",
    "cash_balance",
}


def test_migration_up_from_empty_creates_all_tables(migrated_db: str) -> None:
    engine = create_engine(migrated_db)
    table_names = set(inspect(engine).get_table_names())

    assert {"app_user", "user_settings", "audit_event"}.issubset(table_names)
    assert PHASE_2_TABLES.issubset(table_names)


def test_migration_up_from_phase_1_baseline(temp_db_url: str) -> None:
    """Simulates a real Phase-1 user's existing database: stamped at the Phase-1 head
    revision only, then upgraded forward — not created fresh at the combined head.
    """
    from alembic import command

    from meridian_backend.db.migrations import get_alembic_config

    config = get_alembic_config()
    command.upgrade(config, "51a8f2d86efb")  # Phase 1 head

    engine = create_engine(temp_db_url)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO app_user (id, created_at) VALUES (1, '2026-01-01')"))
    phase_1_tables = set(inspect(engine).get_table_names())
    assert PHASE_2_TABLES.isdisjoint(phase_1_tables)

    command.upgrade(config, "head")

    table_names = set(inspect(engine).get_table_names())
    assert PHASE_2_TABLES.issubset(table_names)
    with engine.begin() as conn:
        preserved = conn.execute(text("SELECT id FROM app_user")).scalars().all()
    assert preserved == [1]
