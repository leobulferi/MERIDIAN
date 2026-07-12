"""Market-data cache and provider bookkeeping tables (CLAUDE.md Phase 3 §2). Every row
carries the same provenance fields the API surfaces — the cache is never a place where
provenance gets silently dropped.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel, UniqueConstraint

from meridian_backend.domain.models.core import utcnow


class MarketDataType(StrEnum):
    QUOTE = "quote"
    DAILY_BAR = "daily_bar"


class ProviderStatus(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"
    ERROR = "error"
    UNKNOWN = "unknown"


class MarketDataPoint(SQLModel, table=True):
    __tablename__ = "market_data_point"
    __table_args__ = (
        UniqueConstraint(
            "symbol", "data_type", "trading_date", name="uq_market_data_point_symbol_type_date"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    symbol: str = Field(index=True)
    data_type: MarketDataType
    trading_date: date
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float
    volume: int | None = None
    currency: str

    provider: str
    source_type: str
    freshness: str
    quality_score: float
    retrieved_at: datetime = Field(default_factory=utcnow)
    market_timestamp: datetime | None = None


class ProviderConfiguration(SQLModel, table=True):
    __tablename__ = "provider_configuration"

    id: int | None = Field(default=None, primary_key=True)
    provider_name: str = Field(unique=True, index=True)
    api_key: str | None = None  # server-side only; never sent to the frontend
    enabled: bool = Field(default=True)
    daily_quota: int | None = None
    updated_at: datetime = Field(default_factory=utcnow)


class ProviderHealth(SQLModel, table=True):
    __tablename__ = "provider_health"

    id: int | None = Field(default=None, primary_key=True)
    provider_name: str = Field(unique=True, index=True)
    status: ProviderStatus = Field(default=ProviderStatus.UNKNOWN)
    last_success_at: datetime | None = None
    last_error_at: datetime | None = None
    last_error_message: str | None = None
    requests_today: int = Field(default=0)
    quota_reset_at: datetime | None = None
    updated_at: datetime = Field(default_factory=utcnow)
