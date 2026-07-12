"""core domain: profiles, goals, portfolios, accounts, instruments, positions, transactions, cash

Revision ID: 1be902a24045
Revises: 51a8f2d86efb
Create Date: 2026-07-12 13:31:50.871224

"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

revision: str = "1be902a24045"
down_revision: str | Sequence[str] | None = "51a8f2d86efb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "instrument",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column(
            "asset_class",
            sa.Enum(
                "EQUITY",
                "ETF",
                "BOND",
                "FUND",
                "CRYPTO",
                "CASH",
                "COMMODITY",
                "OTHER",
                name="assetclass",
            ),
            nullable=False,
        ),
        sa.Column(
            "capability_status",
            sa.Enum("FULL", "PARTIAL", "DATA_ONLY", "UNSUPPORTED", name="capabilitystatus"),
            nullable=False,
        ),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "financial_profile",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("base_currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("country", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("age_range", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column(
            "employment_stability",
            sa.Enum("STABLE", "VARIABLE", "UNSTABLE", name="employmentstability"),
            nullable=True,
        ),
        sa.Column("net_monthly_income", sa.Float(), nullable=True),
        sa.Column("essential_monthly_expenses", sa.Float(), nullable=True),
        sa.Column("emergency_fund_amount", sa.Float(), nullable=True),
        sa.Column("has_debts", sa.Boolean(), nullable=False),
        sa.Column("debts_total_amount", sa.Float(), nullable=True),
        sa.Column("debts_avg_rate_pct", sa.Float(), nullable=True),
        sa.Column("initial_capital", sa.Float(), nullable=True),
        sa.Column("monthly_contribution", sa.Float(), nullable=True),
        sa.Column("liquidity_needs_months", sa.Integer(), nullable=True),
        sa.Column("horizon_years", sa.Integer(), nullable=True),
        sa.Column(
            "loss_tolerance", sa.Enum("LOW", "MEDIUM", "HIGH", name="losstolerance"), nullable=True
        ),
        sa.Column(
            "experience_level",
            sa.Enum("NONE", "BASIC", "INTERMEDIATE", "ADVANCED", name="experiencelevel"),
            nullable=True,
        ),
        sa.Column(
            "drawdown_reaction",
            sa.Enum("SELL_ALL", "SELL_SOME", "DO_NOTHING", "BUY_MORE", name="drawdownreaction"),
            nullable=True,
        ),
        sa.Column("preferred_asset_classes_csv", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column(
            "prohibited_asset_classes_csv", sqlmodel.sql.sqltypes.AutoString(), nullable=True
        ),
        sa.Column(
            "complexity_preference",
            sa.Enum("SIMPLE", "MODERATE", "ADVANCED", name="complexitypreference"),
            nullable=True,
        ),
        sa.Column("dividend_need", sa.Boolean(), nullable=False),
        sa.Column("benchmark_preference", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_financial_profile_user_id"), "financial_profile", ["user_id"], unique=True
    )
    op.create_table(
        "goal",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("target_amount", sa.Float(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("notes", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_goal_user_id"), "goal", ["user_id"], unique=False)
    op.create_table(
        "instrument_identifier",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("id_type", sa.Enum("TICKER", "ISIN", name="identifiertype"), nullable=False),
        sa.Column("value", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.ForeignKeyConstraint(["instrument_id"], ["instrument.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_type", "value", name="uq_instrument_identifier_type_value"),
    )
    op.create_index(
        op.f("ix_instrument_identifier_instrument_id"),
        "instrument_identifier",
        ["instrument_id"],
        unique=False,
    )
    op.create_table(
        "portfolio",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("base_currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_portfolio_is_demo"), "portfolio", ["is_demo"], unique=False)
    op.create_index(op.f("ix_portfolio_user_id"), "portfolio", ["user_id"], unique=False)
    op.create_table(
        "account",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("broker", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("allow_negative_cash", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolio.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_account_portfolio_id"), "account", ["portfolio_id"], unique=False)
    op.create_table(
        "cash_balance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("balance", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id", "currency", name="uq_cash_balance_account_currency"),
    )
    op.create_index(
        op.f("ix_cash_balance_account_id"), "cash_balance", ["account_id"], unique=False
    )
    op.create_table(
        "position",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("avg_cost", sa.Float(), nullable=False),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("opened_at", sa.Date(), nullable=True),
        sa.Column("notes", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"]),
        sa.ForeignKeyConstraint(["instrument_id"], ["instrument.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id", "instrument_id", name="uq_position_account_instrument"),
    )
    op.create_index(op.f("ix_position_account_id"), "position", ["account_id"], unique=False)
    op.create_index(op.f("ix_position_instrument_id"), "position", ["instrument_id"], unique=False)
    op.create_table(
        "transaction",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=True),
        sa.Column(
            "type",
            sa.Enum(
                "BUY", "SELL", "DIVIDEND", "FEE", "DEPOSIT", "WITHDRAWAL", name="transactiontype"
            ),
            nullable=False,
        ),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("fees", sa.Float(), nullable=False),
        sa.Column("currency", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("transacted_at", sa.Date(), nullable=False),
        sa.Column("broker", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("notes", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"]),
        sa.ForeignKeyConstraint(["instrument_id"], ["instrument.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_transaction_account_id"), "transaction", ["account_id"], unique=False)
    op.create_index(
        op.f("ix_transaction_instrument_id"), "transaction", ["instrument_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_transaction_instrument_id"), table_name="transaction")
    op.drop_index(op.f("ix_transaction_account_id"), table_name="transaction")
    op.drop_table("transaction")
    op.drop_index(op.f("ix_position_instrument_id"), table_name="position")
    op.drop_index(op.f("ix_position_account_id"), table_name="position")
    op.drop_table("position")
    op.drop_index(op.f("ix_cash_balance_account_id"), table_name="cash_balance")
    op.drop_table("cash_balance")
    op.drop_index(op.f("ix_account_portfolio_id"), table_name="account")
    op.drop_table("account")
    op.drop_index(op.f("ix_portfolio_user_id"), table_name="portfolio")
    op.drop_index(op.f("ix_portfolio_is_demo"), table_name="portfolio")
    op.drop_table("portfolio")
    op.drop_index(
        op.f("ix_instrument_identifier_instrument_id"), table_name="instrument_identifier"
    )
    op.drop_table("instrument_identifier")
    op.drop_index(op.f("ix_goal_user_id"), table_name="goal")
    op.drop_table("goal")
    op.drop_index(op.f("ix_financial_profile_user_id"), table_name="financial_profile")
    op.drop_table("financial_profile")
    op.drop_table("instrument")
