from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, field_validator

from meridian_backend.domain.schemas.instrument import InstrumentRead
from meridian_backend.domain.schemas.market_data import ProvenanceSchema


class PositionValuation(BaseModel):
    """Never fabricated: `market_price`/`market_value`/`unrealized_pnl` are all `None`
    together with a `not_computable_reason` when no price is available — CLAUDE.md §1/§6.
    """

    market_price: float | None = None
    market_value: float | None = None
    unrealized_pnl: float | None = None
    unrealized_pnl_pct: float | None = None
    provenance: ProvenanceSchema | None = None
    not_computable_reason: str | None = None


class PositionRead(BaseModel):
    id: int
    account_id: int
    instrument: InstrumentRead
    quantity: float
    avg_cost: float
    currency: str
    opened_at: date | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    valuation: PositionValuation


class PositionCreate(BaseModel):
    """Manual position entry. Internally merged (weighted average) with any existing
    position for the same (account, instrument) — see `PositionService.manual_upsert`.
    """

    account_id: int
    instrument_id: int | None = None
    # If instrument_id is not supplied, an instrument is looked up/created from these:
    instrument_name: str | None = None
    asset_class: str | None = None
    ticker: str | None = None
    isin: str | None = None

    quantity: float
    avg_price: float
    fees: float = 0.0
    currency: str = "EUR"
    purchase_date: date | None = None
    notes: str | None = None

    @field_validator("quantity")
    @classmethod
    def _validate_quantity(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Quantity must be positive.")
        return value

    @field_validator("avg_price", "fees")
    @classmethod
    def _validate_non_negative(cls, value: float) -> float:
        if value < 0:
            raise ValueError("Value cannot be negative.")
        return value


class PositionUpdate(BaseModel):
    quantity: float | None = None
    avg_cost: float | None = None
    notes: str | None = None

    @field_validator("quantity", "avg_cost")
    @classmethod
    def _validate_non_negative(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value
