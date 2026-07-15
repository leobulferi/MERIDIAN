"""Fallback chain: configured real provider -> cache (marked CACHED with age) -> demo
(marked DEMO). Never silently substitutes — the freshness label always reflects what
actually happened (CLAUDE.md Phase 3 §7). Also owns quota tracking, provider health, and
the SQLite-backed cache read/write.

Request dedup: a per-(provider,symbol,data_type) lock ensures two near-simultaneous
requests for the same data don't both hit the real provider — the second waiter finds a
fresh cache entry left by the first and uses that instead (see `_locks_for`).
"""

from __future__ import annotations

import threading
from datetime import UTC, date, datetime, timedelta
from math import ceil
from typing import Any

from sqlmodel import Session, select

from meridian_backend.config import get_settings
from meridian_backend.domain.models.instrument import (
    IdentifierType,
    Instrument,
    InstrumentIdentifier,
)
from meridian_backend.domain.models.market_data import (
    MarketDataPoint,
    MarketDataType,
    ProviderConfiguration,
    ProviderHealth,
    ProviderStatus,
)
from meridian_backend.domain.schemas.market_data import (
    CacheStatsSchema,
    GainerSchema,
    GainersResponseSchema,
    HistorySchema,
    InstrumentSearchResultSchema,
    OhlcvBarSchema,
    ProvenanceSchema,
    ProviderStatusSchema,
    QuoteSchema,
)
from meridian_backend.errors import DomainError
from meridian_backend.providers.alpha_vantage import AlphaVantageProvider
from meridian_backend.providers.base import (
    FreshnessCategory,
    Provenance,
    ProviderError,
    Quote,
    SourceType,
)
from meridian_backend.providers.demo_provider import DemoProvider, known_demo_symbols

REAL_PROVIDER_NAME = "alpha_vantage"
# Alpha Vantage's documented free-tier limit (see docs/DATA_PROVIDERS.md) — used as the
# default quota until the user configures their own (e.g. on a paid plan).
DEFAULT_DAILY_QUOTA = {"alpha_vantage": 25}
CACHE_STALE_AFTER = timedelta(hours=20)  # ~1 trading day; EOD data doesn't change intraday
QUOTE_CACHE_QUALITY_DECAY = 0.8
# Low Resource Mode (CLAUDE.md §3): a chart never needs more on-screen points than this to
# read clearly on a small screen, so longer ranges (1Y/MAX) are downsampled server-side
# rather than shipping every raw daily bar to the browser.
MAX_CHART_POINTS = 180

# --- Top weekly gainers (Phase 4.1): a small, curated, liquid US+IT universe, documented
# here rather than hidden — kept intentionally small so scanning it stays within the free
# daily quota. Always available even with zero portfolios (so a fresh/DEMO install shows
# something); merged with every instrument the user has actually added (see
# `_gainers_universe`), deduplicated by symbol.
CURATED_GAINERS_UNIVERSE: list[dict[str, str]] = [
    {"symbol": "AAPL", "name": "Apple Inc.", "currency": "USD", "exchange": "NASDAQ"},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "currency": "USD", "exchange": "NASDAQ"},
    {"symbol": "GOOGL", "name": "Alphabet Inc. Class A", "currency": "USD", "exchange": "NASDAQ"},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "currency": "USD", "exchange": "NASDAQ"},
    {"symbol": "TSLA", "name": "Tesla Inc.", "currency": "USD", "exchange": "NASDAQ"},
    {"symbol": "NVDA", "name": "NVIDIA Corporation", "currency": "USD", "exchange": "NASDAQ"},
    {
        "symbol": "ENI.MI",
        "name": "Eni S.p.A.",
        "currency": "EUR",
        "exchange": "Borsa Italiana",
    },
    {
        "symbol": "RACE.MI",
        "name": "Ferrari N.V.",
        "currency": "EUR",
        "exchange": "Borsa Italiana",
    },
]
GAINERS_TRADING_DAYS = 5
GAINERS_TOP_N = 10

_locks_lock = threading.Lock()
_locks: dict[str, threading.Lock] = {}


def _lock_for(key: str) -> threading.Lock:
    with _locks_lock:
        if key not in _locks:
            _locks[key] = threading.Lock()
        return _locks[key]


def _get_or_create_health(session: Session, provider_name: str) -> ProviderHealth:
    health = session.exec(
        select(ProviderHealth).where(ProviderHealth.provider_name == provider_name)
    ).first()
    if health is None:
        health = ProviderHealth(provider_name=provider_name)
        session.add(health)
        session.commit()
        session.refresh(health)
    return health


def _as_utc(value: datetime) -> datetime:
    """SQLite drops timezone info on stored datetimes — every value written here was
    UTC to begin with (via `utcnow()`/`datetime.now(UTC)`), so re-attach it on read
    rather than comparing naive and aware datetimes (which raises `TypeError`).
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _maybe_reset_daily_quota(health: ProviderHealth) -> None:
    now = datetime.now(UTC)
    reset_at = _as_utc(health.quota_reset_at) if health.quota_reset_at is not None else None
    if reset_at is not None and now >= reset_at:
        health.requests_today = 0
    if reset_at is None or now >= reset_at:
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        health.quota_reset_at = tomorrow


def get_configuration(session: Session, provider_name: str) -> ProviderConfiguration | None:
    return session.exec(
        select(ProviderConfiguration).where(ProviderConfiguration.provider_name == provider_name)
    ).first()


def set_configuration(
    session: Session, provider_name: str, *, api_key: str | None = None, enabled: bool | None = None
) -> ProviderConfiguration:
    config = get_configuration(session, provider_name)
    if config is None:
        config = ProviderConfiguration(provider_name=provider_name)
    if api_key is not None:
        config.api_key = api_key or None
    if enabled is not None:
        config.enabled = enabled
    config.updated_at = datetime.now(UTC)
    session.add(config)
    session.commit()
    session.refresh(config)
    return config


def _quota_available(session: Session, provider_name: str, configured_quota: int | None) -> bool:
    health = _get_or_create_health(session, provider_name)
    _maybe_reset_daily_quota(health)
    session.add(health)
    session.commit()
    quota = (
        configured_quota if configured_quota is not None else DEFAULT_DAILY_QUOTA.get(provider_name)
    )
    if quota is None:
        return True
    return health.requests_today < quota


def _record_success(session: Session, provider_name: str) -> None:
    health = _get_or_create_health(session, provider_name)
    _maybe_reset_daily_quota(health)
    health.requests_today += 1
    health.status = ProviderStatus.OK
    health.last_success_at = datetime.now(UTC)
    health.updated_at = datetime.now(UTC)
    session.add(health)
    session.commit()


def _record_error(session: Session, provider_name: str, message: str, *, quota_error: bool) -> None:
    health = _get_or_create_health(session, provider_name)
    _maybe_reset_daily_quota(health)
    health.status = ProviderStatus.DEGRADED if quota_error else ProviderStatus.ERROR
    health.last_error_at = datetime.now(UTC)
    health.last_error_message = message
    health.updated_at = datetime.now(UTC)
    session.add(health)
    session.commit()


def _real_provider(session: Session) -> AlphaVantageProvider | None:
    config = get_configuration(session, REAL_PROVIDER_NAME)
    api_key = config.api_key if config else None
    enabled = config.enabled if config else True

    if not api_key:
        # No key saved via Settings yet — fall back to the env var (MERIDIAN_
        # ALPHA_VANTAGE_API_KEY), a convenience for scripted/CI setups. The UI-saved
        # key always takes precedence once one exists.
        api_key = get_settings().alpha_vantage_api_key

    if not api_key or not enabled:
        return None
    configured_quota = config.daily_quota if config else None
    if not _quota_available(session, REAL_PROVIDER_NAME, configured_quota):
        return None
    return AlphaVantageProvider(api_key=api_key)


def _read_cache(
    session: Session, symbol: str, data_type: MarketDataType, trading_date: date | None = None
) -> list[MarketDataPoint]:
    stmt = select(MarketDataPoint).where(
        MarketDataPoint.symbol == symbol, MarketDataPoint.data_type == data_type
    )
    if trading_date is not None:
        stmt = stmt.where(MarketDataPoint.trading_date == trading_date)
    stmt = stmt.order_by(MarketDataPoint.trading_date)  # type: ignore[arg-type]
    return list(session.exec(stmt).all())


def _upsert_cache_point(
    session: Session,
    symbol: str,
    data_type: MarketDataType,
    trading_date: date,
    bar_data: dict[str, Any],
    provenance: Provenance,
) -> None:
    existing = session.exec(
        select(MarketDataPoint).where(
            MarketDataPoint.symbol == symbol,
            MarketDataPoint.data_type == data_type,
            MarketDataPoint.trading_date == trading_date,
        )
    ).first()
    point = existing or MarketDataPoint(
        symbol=symbol, data_type=data_type, trading_date=trading_date
    )
    point.open = bar_data.get("open")
    point.high = bar_data.get("high")
    point.low = bar_data.get("low")
    point.close = bar_data["close"]
    point.volume = bar_data.get("volume")
    point.currency = bar_data["currency"]
    point.provider = provenance.provider
    point.source_type = provenance.source_type.value
    point.freshness = provenance.freshness.value
    point.quality_score = provenance.quality_score
    point.retrieved_at = provenance.retrieved_at
    point.market_timestamp = provenance.market_timestamp
    session.add(point)


def _downsample(
    bars: list[OhlcvBarSchema], max_points: int = MAX_CHART_POINTS
) -> tuple[list[OhlcvBarSchema], bool]:
    """Evenly thin `bars` down to at most `max_points`, always keeping the most recent bar
    exact (so "latest price" never reflects a stale, skipped-over point).
    """
    if len(bars) <= max_points:
        return bars, False
    step = ceil(len(bars) / max_points)
    sampled = bars[::step]
    if sampled[-1] is not bars[-1]:
        sampled = [*sampled, bars[-1]]
    return sampled, True


def _to_provenance_schema(p: Provenance) -> ProvenanceSchema:
    return ProvenanceSchema(
        provider=p.provider,
        source_type=p.source_type.value,
        symbol=p.symbol,
        market_timestamp=p.market_timestamp,
        retrieved_at=p.retrieved_at,
        freshness=p.freshness.value,
        known_delay_seconds=p.known_delay_seconds,
        quality_score=p.quality_score,
        error=p.error,
    )


def _quote_to_schema(quote: Quote) -> QuoteSchema:
    return QuoteSchema(
        symbol=quote.symbol,
        price=quote.price,
        currency=quote.currency,
        previous_close=quote.previous_close,
        change_pct=quote.change_pct,
        provenance=_to_provenance_schema(quote.provenance),
        exchange=quote.exchange,
    )


def _cache_row_to_quote(row: MarketDataPoint, previous: MarketDataPoint | None) -> QuoteSchema:
    change_pct = None
    if previous is not None and previous.close:
        change_pct = (row.close - previous.close) / previous.close * 100
    return QuoteSchema(
        symbol=row.symbol,
        price=row.close,
        currency=row.currency,
        previous_close=previous.close if previous else None,
        change_pct=change_pct,
        provenance=ProvenanceSchema(
            provider=row.provider,
            source_type=SourceType.CACHE.value,
            symbol=row.symbol,
            market_timestamp=row.market_timestamp,
            retrieved_at=datetime.now(UTC),
            freshness=FreshnessCategory.CACHED.value,
            known_delay_seconds=None,
            quality_score=round(row.quality_score * QUOTE_CACHE_QUALITY_DECAY, 3),
            error=None,
        ),
    )


def get_quote(session: Session, symbol: str, currency: str) -> QuoteSchema:
    lock = _lock_for(f"quote:{symbol}")
    with lock:
        cached_rows = _read_cache(session, symbol, MarketDataType.QUOTE)
        fresh_cache = None
        if cached_rows:
            latest = cached_rows[-1]
            if datetime.now(UTC) - latest.retrieved_at.replace(tzinfo=UTC) < CACHE_STALE_AFTER:
                fresh_cache = latest

        provider = _real_provider(session)
        if provider is not None and fresh_cache is None:
            try:
                quote = provider.get_latest_quote(symbol, currency)
            except ProviderError as exc:
                quota_error = "rate limit" in str(exc).lower()
                _record_error(session, REAL_PROVIDER_NAME, str(exc), quota_error=quota_error)
            else:
                _record_success(session, REAL_PROVIDER_NAME)
                trading_date = (
                    quote.provenance.market_timestamp.date()
                    if quote.provenance.market_timestamp
                    else date.today()
                )
                _upsert_cache_point(
                    session,
                    symbol,
                    MarketDataType.QUOTE,
                    trading_date,
                    {"close": quote.price, "currency": quote.currency},
                    quote.provenance,
                )
                session.commit()
                return _quote_to_schema(quote)

        cached_rows = _read_cache(session, symbol, MarketDataType.QUOTE)
        if cached_rows:
            latest = cached_rows[-1]
            previous = cached_rows[-2] if len(cached_rows) > 1 else None
            return _cache_row_to_quote(latest, previous)

        if symbol in known_demo_symbols():
            demo_quote = DemoProvider().get_latest_quote(symbol, currency)
            return _quote_to_schema(demo_quote)

        raise DomainError(
            "no_market_data",
            f"No market data is available for '{symbol}' (not computable: no provider, "
            "no cache, and not in the demo universe).",
        )


def get_history(session: Session, symbol: str, currency: str, days: int) -> HistorySchema:
    lock = _lock_for(f"history:{symbol}:{days}")
    with lock:
        cached_rows = _read_cache(session, symbol, MarketDataType.DAILY_BAR)
        cache_is_fresh = bool(cached_rows) and (
            datetime.now(UTC) - cached_rows[-1].retrieved_at.replace(tzinfo=UTC) < CACHE_STALE_AFTER
        )

        provider = _real_provider(session)
        if provider is not None and not cache_is_fresh:
            try:
                history = provider.get_daily_history(symbol, currency, days)
            except ProviderError as exc:
                quota_error = "rate limit" in str(exc).lower()
                _record_error(session, REAL_PROVIDER_NAME, str(exc), quota_error=quota_error)
            else:
                _record_success(session, REAL_PROVIDER_NAME)
                for bar in history.bars:
                    _upsert_cache_point(
                        session,
                        symbol,
                        MarketDataType.DAILY_BAR,
                        bar.trading_date,
                        {
                            "open": bar.open,
                            "high": bar.high,
                            "low": bar.low,
                            "close": bar.close,
                            "volume": bar.volume,
                            "currency": history.currency,
                        },
                        history.provenance,
                    )
                session.commit()
                bars, downsampled = _downsample(
                    [OhlcvBarSchema(**vars(bar)) for bar in history.bars]
                )
                return HistorySchema(
                    symbol=history.symbol,
                    currency=history.currency,
                    bars=bars,
                    provenance=_to_provenance_schema(history.provenance),
                    downsampled=downsampled,
                )

        cached_rows = _read_cache(session, symbol, MarketDataType.DAILY_BAR)
        if cached_rows:
            window = cached_rows[-days:] if days > 0 else cached_rows
            latest = window[-1]
            bars, downsampled = _downsample(
                [
                    OhlcvBarSchema(
                        trading_date=r.trading_date,
                        open=r.open or r.close,
                        high=r.high or r.close,
                        low=r.low or r.close,
                        close=r.close,
                        volume=r.volume or 0,
                    )
                    for r in window
                ]
            )
            return HistorySchema(
                symbol=symbol,
                currency=latest.currency,
                bars=bars,
                provenance=ProvenanceSchema(
                    provider=latest.provider,
                    source_type=SourceType.CACHE.value,
                    symbol=symbol,
                    market_timestamp=latest.market_timestamp,
                    retrieved_at=datetime.now(UTC),
                    freshness=FreshnessCategory.CACHED.value,
                    known_delay_seconds=None,
                    quality_score=round(latest.quality_score * QUOTE_CACHE_QUALITY_DECAY, 3),
                    error=None,
                ),
                downsampled=downsampled,
            )

        if symbol in known_demo_symbols():
            demo_history = DemoProvider().get_daily_history(symbol, currency, days)
            bars, downsampled = _downsample(
                [OhlcvBarSchema(**vars(bar)) for bar in demo_history.bars]
            )
            return HistorySchema(
                symbol=demo_history.symbol,
                currency=demo_history.currency,
                bars=bars,
                provenance=_to_provenance_schema(demo_history.provenance),
                downsampled=downsampled,
            )

        raise DomainError(
            "no_market_data",
            f"No market data is available for '{symbol}' (not computable: no provider, "
            "no cache, and not in the demo universe).",
        )


def search_instruments(session: Session, query: str) -> list[InstrumentSearchResultSchema]:
    provider = _real_provider(session)
    if provider is not None:
        try:
            results = provider.search_instruments(query)
        except ProviderError as exc:
            quota_error = "rate limit" in str(exc).lower()
            _record_error(session, REAL_PROVIDER_NAME, str(exc), quota_error=quota_error)
        else:
            _record_success(session, REAL_PROVIDER_NAME)
            return [
                InstrumentSearchResultSchema(
                    symbol=r.symbol,
                    name=r.name,
                    asset_class=r.asset_class,
                    currency=r.currency,
                    provenance=_to_provenance_schema(r.provenance),
                    exchange=r.exchange,
                )
                for r in results
            ]

    demo_results = DemoProvider().search_instruments(query)
    return [
        InstrumentSearchResultSchema(
            symbol=r.symbol,
            name=r.name,
            asset_class=r.asset_class,
            currency=r.currency,
            provenance=_to_provenance_schema(r.provenance),
            exchange=r.exchange,
        )
        for r in demo_results
    ]


def _gainers_universe(session: Session) -> list[dict[str, str]]:
    """Curated universe + every real instrument the user has added (via its ticker
    identifier — an instrument with no ticker can't be looked up and is skipped),
    deduplicated by symbol. The curated entries are always present so a fresh install
    (zero portfolios) still has something to show.
    """
    universe = list(CURATED_GAINERS_UNIVERSE)
    seen = {row["symbol"] for row in universe}
    rows = session.exec(
        select(InstrumentIdentifier, Instrument)
        .join(Instrument, InstrumentIdentifier.instrument_id == Instrument.id)  # type: ignore[arg-type]
        .where(InstrumentIdentifier.id_type == IdentifierType.TICKER)
    ).all()
    for identifier, instrument in rows:
        if identifier.value in seen:
            continue
        seen.add(identifier.value)
        universe.append(
            {
                "symbol": identifier.value,
                "name": instrument.name,
                "currency": instrument.currency,
                "exchange": instrument.exchange or "",
            }
        )
    return universe


def get_top_gainers(session: Session) -> GainersResponseSchema:
    """Top `GAINERS_TOP_N` by % change over the trailing `GAINERS_TRADING_DAYS` trading
    days, from `_gainers_universe`. Quota-aware: reuses `get_history`'s existing
    cache/dedup/fallback chain per symbol rather than a separate code path, so this never
    bypasses the daily-quota tracking or hits the real provider more than once per symbol
    per cache window.
    """
    universe = _gainers_universe(session)
    gainers: list[GainerSchema] = []
    for entry in universe:
        try:
            history = get_history(
                session, entry["symbol"], entry["currency"], GAINERS_TRADING_DAYS + 1
            )
        except DomainError:
            continue  # not computable for this symbol right now — skip, don't guess
        bars = history.bars
        if len(bars) < 2:
            continue
        first, last = bars[0], bars[-1]
        if first.close <= 0:
            continue
        change_pct = (last.close - first.close) / first.close * 100
        gainers.append(
            GainerSchema(
                symbol=entry["symbol"],
                name=entry["name"],
                exchange=entry["exchange"] or None,
                currency=history.currency,
                change_pct=round(change_pct, 2),
                latest_price=last.close,
                provenance=history.provenance,
            )
        )

    gainers.sort(key=lambda g: g.change_pct, reverse=True)
    return GainersResponseSchema(
        items=gainers[:GAINERS_TOP_N],
        universe_size=len(universe),
        trading_days=GAINERS_TRADING_DAYS,
    )


def get_provider_statuses(session: Session) -> list[ProviderStatusSchema]:
    statuses = []
    for provider_name in (REAL_PROVIDER_NAME, "demo"):
        config = get_configuration(session, provider_name)
        health = _get_or_create_health(session, provider_name)
        _maybe_reset_daily_quota(health)
        session.add(health)
        session.commit()
        statuses.append(
            ProviderStatusSchema(
                provider_name=provider_name,
                enabled=config.enabled if config else (provider_name == "demo"),
                has_api_key=bool(config and config.api_key),
                status=health.status.value,
                last_success_at=health.last_success_at,
                last_error_at=health.last_error_at,
                last_error_message=health.last_error_message,
                requests_today=health.requests_today,
                daily_quota=(
                    config.daily_quota
                    if config and config.daily_quota is not None
                    else DEFAULT_DAILY_QUOTA.get(provider_name)
                ),
                quota_reset_at=health.quota_reset_at,
            )
        )
    return statuses


def get_cache_stats(session: Session) -> CacheStatsSchema:
    rows = session.exec(select(MarketDataPoint)).all()
    if not rows:
        return CacheStatsSchema(total_points=0, oldest_retrieved_at=None, newest_retrieved_at=None)
    timestamps = [r.retrieved_at for r in rows]
    return CacheStatsSchema(
        total_points=len(rows),
        oldest_retrieved_at=min(timestamps),
        newest_retrieved_at=max(timestamps),
    )


def clear_cache(session: Session) -> int:
    rows = session.exec(select(MarketDataPoint)).all()
    count = len(rows)
    for row in rows:
        session.delete(row)
    session.commit()
    return count
