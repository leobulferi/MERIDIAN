"""decisions: decision and decision_evidence tables

Revision ID: 0ce445508452
Revises: 437c94a8ddda
Create Date: 2026-07-13 10:51:42.439506

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "0ce445508452"
down_revision: str | Sequence[str] | None = "437c94a8ddda"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "decision",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("position_id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column(
            "action",
            sa.Enum(
                "BUY",
                "BUY_GRADUALLY",
                "HOLD",
                "REDUCE",
                "SELL",
                "AVOID",
                "WAIT",
                name="decisionaction",
            ),
            nullable=False,
        ),
        sa.Column("current_weight_pct", sa.Float(), nullable=True),
        sa.Column("target_weight_pct", sa.Float(), nullable=True),
        sa.Column("indicative_amount", sa.Float(), nullable=True),
        sa.Column("indicative_amount_currency", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column(
            "indicative_amount_not_computable_reason",
            sqlmodel.sql.sqltypes.AutoString(),
            nullable=True,
        ),
        sa.Column("entry_price_low", sa.Float(), nullable=True),
        sa.Column("entry_price_high", sa.Float(), nullable=True),
        sa.Column("horizon", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("review_date", sa.Date(), nullable=False),
        sa.Column("confidence_overall", sa.Float(), nullable=False),
        sa.Column("confidence_data_quality", sa.Float(), nullable=False),
        sa.Column("confidence_model_agreement", sa.Float(), nullable=False),
        sa.Column("confidence_portfolio_fit", sa.Float(), nullable=False),
        sa.Column("combined_score", sa.Float(), nullable=False),
        sa.Column("freshness", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("model_version", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("inputs_snapshot_json", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("dismissed", sa.Boolean(), nullable=False),
        sa.Column("dismissed_at", sa.DateTime(), nullable=True),
        sa.Column("snoozed_until", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["instrument.id"]),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolio.id"]),
        sa.ForeignKeyConstraint(["position_id"], ["position.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_decision_created_at"), "decision", ["created_at"], unique=False)
    op.create_index(op.f("ix_decision_instrument_id"), "decision", ["instrument_id"], unique=False)
    op.create_index(op.f("ix_decision_portfolio_id"), "decision", ["portfolio_id"], unique=False)
    op.create_index(op.f("ix_decision_position_id"), "decision", ["position_id"], unique=False)
    op.create_table(
        "decision_evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("decision_id", sa.Integer(), nullable=False),
        sa.Column(
            "kind",
            sa.Enum(
                "SUPPORTING", "CONTRARY", "RISK", "ASSUMPTION", "INVALIDATION", name="evidencekind"
            ),
            nullable=False,
        ),
        sa.Column("code", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("params_json", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.ForeignKeyConstraint(["decision_id"], ["decision.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_decision_evidence_decision_id"), "decision_evidence", ["decision_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_decision_evidence_decision_id"), table_name="decision_evidence")
    op.drop_table("decision_evidence")
    op.drop_index(op.f("ix_decision_position_id"), table_name="decision")
    op.drop_index(op.f("ix_decision_portfolio_id"), table_name="decision")
    op.drop_index(op.f("ix_decision_instrument_id"), table_name="decision")
    op.drop_index(op.f("ix_decision_created_at"), table_name="decision")
    op.drop_table("decision")
