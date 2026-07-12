from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, field_validator

from meridian_backend.domain.models import TransactionType


class TransactionRead(BaseModel):
    id: int
    account_id: int
    instrument_id: int | None
    instrument_name: str | None
    type: TransactionType
    quantity: float | None
    price: float | None
    fees: float
    currency: str
    amount: float
    transacted_at: date
    broker: str | None
    notes: str | None
    created_at: datetime


class TransactionCreate(BaseModel):
    account_id: int
    instrument_id: int | None = None
    type: TransactionType
    quantity: float | None = None
    price: float | None = None
    fees: float = 0.0
    currency: str = "EUR"
    amount: float | None = None
    transacted_at: date
    broker: str | None = None
    notes: str | None = None

    @field_validator("fees")
    @classmethod
    def _validate_fees(cls, value: float) -> float:
        if value < 0:
            raise ValueError("Fees cannot be negative.")
        return value

    @field_validator("quantity", "price")
    @classmethod
    def _validate_non_negative(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value
