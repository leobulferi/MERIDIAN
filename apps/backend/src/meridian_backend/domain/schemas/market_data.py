from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class ProvenanceSchema(BaseModel):
    provider: str
    source_type: str
    symbol: str
    market_timestamp: datetime | None
    retrieved_at: datetime
    freshness: str
    known_delay_seconds: int | None
    quality_score: float
    error: str | None = None


class QuoteSchema(BaseModel):
    symbol: str
    price: float
    currency: str
    previous_close: float | None
    change_pct: float | None
    provenance: ProvenanceSchema
    exchange: str | None = None


class OhlcvBarSchema(BaseModel):
    trading_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class HistorySchema(BaseModel):
    symbol: str
    currency: str
    bars: list[OhlcvBarSchema]
    provenance: ProvenanceSchema
    downsampled: bool = False


class InstrumentSearchResultSchema(BaseModel):
    symbol: str
    name: str
    asset_class: str
    currency: str
    provenance: ProvenanceSchema
    exchange: str | None = None


class GainerSchema(BaseModel):
    symbol: str
    name: str
    exchange: str | None
    currency: str
    change_pct: float
    latest_price: float
    provenance: ProvenanceSchema


class GainersResponseSchema(BaseModel):
    items: list[GainerSchema]
    # Honest label for what "top" means here — never implied to be the full market.
    universe_size: int
    trading_days: int


class ProviderStatusSchema(BaseModel):
    provider_name: str
    enabled: bool
    has_api_key: bool
    status: str
    last_success_at: datetime | None
    last_error_at: datetime | None
    last_error_message: str | None
    requests_today: int
    daily_quota: int | None
    quota_reset_at: datetime | None


class CacheStatsSchema(BaseModel):
    total_points: int
    oldest_retrieved_at: datetime | None
    newest_retrieved_at: datetime | None


class ProviderConfigurationUpdate(BaseModel):
    api_key: str | None = None
    enabled: bool | None = None
