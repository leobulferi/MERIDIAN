from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, field_validator

from meridian_backend.domain.models import (
    ALLOWED_CURRENCIES,
    AssetClass,
    CapabilityStatus,
    IdentifierType,
)


class InstrumentIdentifierRead(BaseModel):
    id_type: IdentifierType
    value: str


class InstrumentRead(BaseModel):
    id: int
    name: str
    asset_class: AssetClass
    capability_status: CapabilityStatus
    currency: str
    exchange: str | None
    identifiers: list[InstrumentIdentifierRead]
    created_at: datetime


class InstrumentCreate(BaseModel):
    name: str
    asset_class: AssetClass
    currency: str = "EUR"
    exchange: str | None = None
    ticker: str | None = None
    isin: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty.")
        return stripped

    @field_validator("currency")
    @classmethod
    def _validate_currency(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in ALLOWED_CURRENCIES:
            allowed = ", ".join(sorted(ALLOWED_CURRENCIES))
            raise ValueError(f"Unsupported currency '{value}'. Allowed values: {allowed}.")
        return normalized

    @field_validator("ticker", "isin")
    @classmethod
    def _normalize_identifier(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip().upper()
        return stripped or None
