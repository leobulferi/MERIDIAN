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
    """Manual position entry — value-based by default (Phase 4.1): the user provides the
    *current total value* of the holding (what their broker app shows today) and Meridian
    derives the share quantity from the latest verified price, supporting fractional
    shares end-to-end. `quantity` is a manual-entry fallback, required only when no live
    price is available for the instrument (see `position_service._resolve_quantity_and_cost`)
    — never silently guessed. `total_cost` is optional and is the *total* amount originally
    paid for the whole position (in `currency`), NOT a per-share price — Phase 4.2 replaced
    the old per-share `avg_price` field after it was found to silently corrupt P&L when users
    (naturally) typed a total-sounding number into what they assumed was a total field. If
    given, cost basis is `total_cost / quantity`; if omitted, `current_value` doubles as the
    cost basis, so P&L tracks from the entry date onward. Internally merged (weighted
    average) with any existing position for the same (account, instrument) — see
    `position_service.manual_upsert_position`.
    """

    account_id: int
    instrument_id: int | None = None
    # If instrument_id is not supplied, an instrument is looked up/created from these:
    instrument_name: str | None = None
    asset_class: str | None = None
    exchange: str | None = None
    ticker: str | None = None
    isin: str | None = None

    current_value: float
    total_cost: float | None = None
    quantity: float | None = None
    currency: str = "EUR"
    purchase_date: date | None = None
    notes: str | None = None

    @field_validator("current_value")
    @classmethod
    def _validate_current_value(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Current value must be positive.")
        return value

    @field_validator("quantity")
    @classmethod
    def _validate_quantity(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("Quantity must be positive.")
        return value

    @field_validator("total_cost")
    @classmethod
    def _validate_total_cost(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value


class PositionUpdate(BaseModel):
    """Edits a position in place (no merge) — same value-based or manual-quantity rules as
    `PositionCreate` apply when `current_value` is supplied, see
    `position_service.update_position`. All fields are optional; only supplied fields
    change. `account_id`/`instrument_id` reassign the position and are rejected if that
    target (account, instrument) pair already belongs to a *different* position (an edit is
    a 1:1 correction, not a merge — use the create endpoint to merge, or delete first).
    """

    account_id: int | None = None
    instrument_id: int | None = None
    current_value: float | None = None
    total_cost: float | None = None
    quantity: float | None = None
    currency: str | None = None
    purchase_date: date | None = None
    notes: str | None = None

    @field_validator("current_value")
    @classmethod
    def _validate_current_value(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("Current value must be positive.")
        return value

    @field_validator("quantity")
    @classmethod
    def _validate_quantity(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("Quantity must be positive.")
        return value

    @field_validator("total_cost")
    @classmethod
    def _validate_total_cost(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("Value cannot be negative.")
        return value
