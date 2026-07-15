"""Provider-agnostic market-data interfaces and provenance types (CLAUDE.md Phase 3 §1-3).

Every provider (`DemoProvider`, `AlphaVantageProvider`, future ones) implements
`MarketDataProvider`. Every value a provider returns is wrapped with `Provenance` —
there is no code path that returns a price without it. `freshness` must never be upgraded
optimistically: when in doubt, categorize conservatively (CLAUDE.md §1: confidence must
decrease when data quality decreases, never the reverse).

Capability slots for intraday/fundamentals/dividends/news/macro are declared here but not
implemented by any v0.1 provider — `NotImplementedError` is the correct behavior for them,
not a stub that returns fake data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Protocol


class FreshnessCategory(StrEnum):
    REALTIME = "realtime"
    DELAYED = "delayed"
    EOD = "eod"
    CACHED = "cached"
    DEMO = "demo"
    SIMULATED = "simulated"


class SourceType(StrEnum):
    API = "api"
    CACHE = "cache"
    FIXTURE = "fixture"


def utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass
class Provenance:
    provider: str
    source_type: SourceType
    symbol: str
    market_timestamp: datetime | None
    retrieved_at: datetime
    freshness: FreshnessCategory
    known_delay_seconds: int | None
    quality_score: float  # 0.0 (untrustworthy) .. 1.0 (best available)
    error: str | None = None


@dataclass
class Quote:
    symbol: str
    price: float
    currency: str
    previous_close: float | None
    change_pct: float | None
    provenance: Provenance = field(kw_only=True)
    exchange: str | None = None


@dataclass
class OhlcvBar:
    trading_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass
class HistoryResult:
    symbol: str
    currency: str
    bars: list[OhlcvBar]
    provenance: Provenance = field(kw_only=True)
    # True when the caller asked for more points than were returned because the range
    # was long enough to be server-downsampled (Low Resource Mode, CLAUDE.md §3) rather
    # than every raw daily bar being sent to the browser.
    downsampled: bool = False


@dataclass
class InstrumentSearchResult:
    symbol: str
    name: str
    asset_class: str
    currency: str
    provenance: Provenance = field(kw_only=True)
    # Exchange/region label so search results can show US vs Italian (or other) listings
    # distinctly. `None` when a provider genuinely doesn't report one (never guessed).
    exchange: str | None = None


class ProviderError(Exception):
    """Raised by a provider adapter on any failure (network, parsing, quota, unknown
    symbol). The registry catches this to advance the fallback chain — it is never
    surfaced to the API caller directly as a 500.
    """


class MarketDataProvider(Protocol):
    """The v0.1 capability set. `name` must be stable — it's stored verbatim in
    `Provenance.provider` and in the `ProviderHealth`/`ProviderConfiguration` tables.
    """

    name: str

    def search_instruments(self, query: str) -> list[InstrumentSearchResult]: ...

    def get_latest_quote(self, symbol: str, currency: str) -> Quote: ...

    def get_daily_history(self, symbol: str, currency: str, days: int) -> HistoryResult: ...

    # --- Declared but not implemented by any v0.1 provider (CLAUDE.md Phase 3 §1) ---

    def get_intraday(self, symbol: str) -> None:
        raise NotImplementedError("Intraday data is not implemented in v0.1.")

    def get_fundamentals(self, symbol: str) -> None:
        raise NotImplementedError("Fundamentals are not implemented in v0.1.")

    def get_dividends(self, symbol: str) -> None:
        raise NotImplementedError("A dedicated dividends feed is not implemented in v0.1.")

    def get_news(self, symbol: str) -> None:
        raise NotImplementedError("News is not implemented in v0.1.")

    def get_macro(self, indicator: str) -> None:
        raise NotImplementedError("Macro data is not implemented in v0.1.")
