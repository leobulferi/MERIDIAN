"""market data: cache, provider configuration, provider health

Revision ID: 437c94a8ddda
Revises: 1be902a24045
Create Date: 2026-07-12 20:15:19.003438

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "437c94a8ddda"
down_revision: str | Sequence[str] | None = "1be902a24045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "market_data_point",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("symbol", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column(
            "data_type", sa.Enum("QUOTE", "DAILY_BAR", name="marketdatatype"), nullable=False
        ),
        sa.Column("trading_date", sa.Date(), nullable=False),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Integer(), nullable=True),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("provider", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("source_type", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("freshness", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(), nullable=False),
        sa.Column("market_timestamp", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "symbol", "data_type", "trading_date", name="uq_market_data_point_symbol_type_date"
        ),
    )
    op.create_index(
        op.f("ix_market_data_point_symbol"), "market_data_point", ["symbol"], unique=False
    )
    op.create_table(
        "provider_configuration",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("api_key", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("daily_quota", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_provider_configuration_provider_name"),
        "provider_configuration",
        ["provider_name"],
        unique=True,
    )
    op.create_table(
        "provider_health",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("OK", "DEGRADED", "ERROR", "UNKNOWN", name="providerstatus"),
            nullable=False,
        ),
        sa.Column("last_success_at", sa.DateTime(), nullable=True),
        sa.Column("last_error_at", sa.DateTime(), nullable=True),
        sa.Column("last_error_message", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("requests_today", sa.Integer(), nullable=False),
        sa.Column("quota_reset_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_provider_health_provider_name"), "provider_health", ["provider_name"], unique=True
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_provider_health_provider_name"), table_name="provider_health")
    op.drop_table("provider_health")
    op.drop_index(
        op.f("ix_provider_configuration_provider_name"), table_name="provider_configuration"
    )
    op.drop_table("provider_configuration")
    op.drop_index(op.f("ix_market_data_point_symbol"), table_name="market_data_point")
    op.drop_table("market_data_point")
