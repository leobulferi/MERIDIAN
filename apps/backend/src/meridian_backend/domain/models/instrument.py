"""Instruments are global reference data (not user-scoped): the same ticker/ISIN is shared
across all portfolios/accounts. `capability_status` records how far Meridian's analysis can
go for a given asset class in v0.1 (CLAUDE.md §9 asset-class capability flags) — equities
and ETFs are FULL-track; everything else is stored but never silently analyzed as if FULL.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel, UniqueConstraint

from meridian_backend.domain.models.core import utcnow


class AssetClass(StrEnum):
    EQUITY = "equity"
    ETF = "etf"
    BOND = "bond"
    FUND = "fund"
    CRYPTO = "crypto"
    CASH = "cash"
    COMMODITY = "commodity"
    OTHER = "other"


class CapabilityStatus(StrEnum):
    FULL = "full"
    PARTIAL = "partial"
    DATA_ONLY = "data_only"
    UNSUPPORTED = "unsupported"


# v0.1 capability matrix — see CLAUDE.md §9. Revisit as later phases add coverage.
ASSET_CLASS_CAPABILITY: dict[AssetClass, CapabilityStatus] = {
    AssetClass.EQUITY: CapabilityStatus.FULL,
    AssetClass.ETF: CapabilityStatus.FULL,
    AssetClass.BOND: CapabilityStatus.PARTIAL,
    AssetClass.FUND: CapabilityStatus.PARTIAL,
    AssetClass.CRYPTO: CapabilityStatus.DATA_ONLY,
    AssetClass.COMMODITY: CapabilityStatus.DATA_ONLY,
    AssetClass.CASH: CapabilityStatus.DATA_ONLY,
    AssetClass.OTHER: CapabilityStatus.UNSUPPORTED,
}


class IdentifierType(StrEnum):
    TICKER = "ticker"
    ISIN = "isin"


class Instrument(SQLModel, table=True):
    __tablename__ = "instrument"

    id: int | None = Field(default=None, primary_key=True)
    name: str
    asset_class: AssetClass
    capability_status: CapabilityStatus
    currency: str = Field(default="EUR")
    # Exchange/region label (e.g. "NASDAQ", "Borsa Italiana") — nullable: only set when a
    # provider or the user actually reported one, never inferred (Phase 4.1).
    exchange: str | None = Field(default=None)

    created_at: datetime = Field(default_factory=utcnow)


class InstrumentIdentifier(SQLModel, table=True):
    __tablename__ = "instrument_identifier"
    __table_args__ = (
        UniqueConstraint("id_type", "value", name="uq_instrument_identifier_type_value"),
    )

    id: int | None = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instrument.id", index=True)
    id_type: IdentifierType
    value: str
