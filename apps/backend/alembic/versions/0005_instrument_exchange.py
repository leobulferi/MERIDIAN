"""instrument exchange field

Revision ID: 684880a8d129
Revises: 0ce445508452
Create Date: 2026-07-15 12:19:48.272686

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "684880a8d129"
down_revision: str | Sequence[str] | None = "0ce445508452"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "instrument", sa.Column("exchange", sqlmodel.sql.sqltypes.AutoString(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("instrument", "exchange")
