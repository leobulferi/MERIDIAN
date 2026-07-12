"""Transactions are the append-only ledger; `amount` is always the transaction's net cash
effect (positive = inflow, negative = outflow), computed by `TransactionService` — never
trusted from the client — so it stays consistent with `CashBalance`.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel, UniqueConstraint

from meridian_backend.domain.models.core import utcnow


class TransactionType(StrEnum):
    BUY = "buy"
    SELL = "sell"
    DIVIDEND = "dividend"
    FEE = "fee"
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"


class Transaction(SQLModel, table=True):
    __tablename__ = "transaction"

    id: int | None = Field(default=None, primary_key=True)
    account_id: int = Field(foreign_key="account.id", index=True)
    instrument_id: int | None = Field(default=None, foreign_key="instrument.id", index=True)
    type: TransactionType
    quantity: float | None = None
    price: float | None = None
    fees: float = Field(default=0.0)
    currency: str
    amount: float
    transacted_at: date
    broker: str | None = None
    notes: str | None = None

    created_at: datetime = Field(default_factory=utcnow)


class CashBalance(SQLModel, table=True):
    __tablename__ = "cash_balance"
    __table_args__ = (
        UniqueConstraint("account_id", "currency", name="uq_cash_balance_account_currency"),
    )

    id: int | None = Field(default=None, primary_key=True)
    account_id: int = Field(foreign_key="account.id", index=True)
    currency: str
    balance: float = Field(default=0.0)

    updated_at: datetime = Field(default_factory=utcnow)
