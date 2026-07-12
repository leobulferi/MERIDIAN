"""Provider abstraction contract, fallback chain, cache, quota tracking, and valuation
(CLAUDE.md Phase 3). Every assertion here checks that provenance/freshness is complete
and honest, per the phase's core "never fabricate" requirement.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models.market_data import (
    MarketDataPoint,
    MarketDataType,
    ProviderHealth,
)
from meridian_backend.providers.alpha_vantage import AlphaVantageProvider
from meridian_backend.providers.base import (
    FreshnessCategory,
    Provenance,
    ProviderError,
    Quote,
    SourceType,
)
from meridian_backend.providers.demo_provider import DemoProvider

DEMO_SYMBOL = "AAPL"  # known to exist in data/demo/market/


# --- DemoProvider contract ---


def test_demo_provider_quote_has_complete_provenance() -> None:
    quote = DemoProvider().get_latest_quote(DEMO_SYMBOL, "USD")
    p = quote.provenance
    assert p.provider == "demo"
    assert p.source_type == SourceType.FIXTURE
    assert p.symbol == DEMO_SYMBOL
    assert p.market_timestamp is not None
    assert p.retrieved_at is not None
    assert p.freshness == FreshnessCategory.DEMO
    assert 0.0 <= p.quality_score <= 1.0
    assert p.error is None


def test_demo_provider_history_has_complete_provenance_and_bars() -> None:
    history = DemoProvider().get_daily_history(DEMO_SYMBOL, "USD", 30)
    assert len(history.bars) == 30
    assert history.provenance.freshness == FreshnessCategory.DEMO
    for bar in history.bars:
        assert bar.high >= bar.low >= 0
        assert bar.volume >= 0


def test_demo_provider_unknown_symbol_raises_provider_error() -> None:
    with pytest.raises(ProviderError):
        DemoProvider().get_latest_quote("NOT_A_REAL_SYMBOL", "USD")


def test_demo_provider_capability_slots_are_not_implemented() -> None:
    provider = DemoProvider()
    for method_name in ("get_intraday", "get_fundamentals", "get_dividends", "get_news"):
        with pytest.raises(NotImplementedError):
            getattr(provider, method_name)(DEMO_SYMBOL)
    with pytest.raises(NotImplementedError):
        provider.get_macro("gdp")


# --- Fallback chain (no provider configured -> demo) ---


def test_quote_falls_back_to_demo_when_no_real_provider_configured(client: TestClient) -> None:
    response = client.get(
        "/api/v1/market-data/quote", params={"symbol": DEMO_SYMBOL, "currency": "USD"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provenance"]["provider"] == "demo"
    assert body["provenance"]["freshness"] == "demo"


def test_quote_unknown_symbol_with_no_provider_and_no_cache_is_not_computable(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/market-data/quote", params={"symbol": "TOTALLY_UNKNOWN", "currency": "USD"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "no_market_data"


# --- Fallback chain: real provider succeeds -> cached; real fails -> cache; quota blocks ---


def test_quote_uses_real_provider_and_writes_cache_when_configured(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.put(
        "/api/v1/providers/alpha_vantage/configuration",
        json={"api_key": "fake-key", "enabled": True},
    )

    canned = Quote(
        symbol="IBM",
        price=287.56,
        currency="USD",
        previous_close=295.30,
        change_pct=-2.62,
        provenance=Provenance(
            provider="alpha_vantage",
            source_type=SourceType.API,
            symbol="IBM",
            market_timestamp=datetime(2026, 7, 10, tzinfo=UTC),
            retrieved_at=datetime.now(UTC),
            freshness=FreshnessCategory.EOD,
            known_delay_seconds=None,
            quality_score=0.9,
        ),
    )
    monkeypatch.setattr(AlphaVantageProvider, "get_latest_quote", lambda self, s, c: canned)

    response = client.get("/api/v1/market-data/quote", params={"symbol": "IBM", "currency": "USD"})
    assert response.status_code == 200
    body = response.json()
    assert body["provenance"]["provider"] == "alpha_vantage"
    assert body["provenance"]["freshness"] == "eod"
    assert body["price"] == pytest.approx(287.56)

    with Session(get_engine()) as session:
        cached = session.exec(
            select(MarketDataPoint).where(
                MarketDataPoint.symbol == "IBM", MarketDataPoint.data_type == MarketDataType.QUOTE
            )
        ).first()
    assert cached is not None
    assert cached.close == pytest.approx(287.56)
    assert cached.provider == "alpha_vantage"


def test_quote_uses_env_var_api_key_when_no_db_config_saved(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No PUT to /providers/.../configuration in this test — the env var
    (MERIDIAN_ALPHA_VANTAGE_API_KEY) alone should be enough to activate the real
    provider, per .env.example's documented fallback.
    """
    from meridian_backend.config import get_settings

    monkeypatch.setenv("MERIDIAN_ALPHA_VANTAGE_API_KEY", "env-fallback-key")
    get_settings.cache_clear()  # app startup already cached settings without this var

    canned = Quote(
        symbol="IBM",
        price=100.0,
        currency="USD",
        previous_close=99.0,
        change_pct=1.01,
        provenance=Provenance(
            provider="alpha_vantage",
            source_type=SourceType.API,
            symbol="IBM",
            market_timestamp=datetime(2026, 7, 10, tzinfo=UTC),
            retrieved_at=datetime.now(UTC),
            freshness=FreshnessCategory.EOD,
            known_delay_seconds=None,
            quality_score=0.9,
        ),
    )
    captured_key: list[str] = []

    def _fake_get_latest_quote(self: AlphaVantageProvider, symbol: str, currency: str) -> Quote:
        captured_key.append(self.api_key)
        return canned

    monkeypatch.setattr(AlphaVantageProvider, "get_latest_quote", _fake_get_latest_quote)

    response = client.get("/api/v1/market-data/quote", params={"symbol": "IBM", "currency": "USD"})

    assert response.status_code == 200
    assert response.json()["provenance"]["provider"] == "alpha_vantage"
    assert captured_key == ["env-fallback-key"]


def test_quote_falls_back_to_cache_when_real_provider_fails(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.put(
        "/api/v1/providers/alpha_vantage/configuration",
        json={"api_key": "fake-key", "enabled": True},
    )

    # Seed a stale-but-present cache row directly (older than the freshness window).
    with Session(get_engine()) as session:
        session.add(
            MarketDataPoint(
                symbol="MSFT",
                data_type=MarketDataType.QUOTE,
                trading_date=datetime.now(UTC).date() - timedelta(days=2),
                close=310.0,
                currency="USD",
                provider="alpha_vantage",
                source_type="api",
                freshness="eod",
                quality_score=0.9,
                retrieved_at=datetime.now(UTC) - timedelta(hours=48),
                market_timestamp=datetime.now(UTC) - timedelta(days=2),
            )
        )
        session.commit()

    def _fail(self: AlphaVantageProvider, symbol: str, currency: str) -> Quote:
        raise ProviderError("simulated network failure")

    monkeypatch.setattr(AlphaVantageProvider, "get_latest_quote", _fail)

    response = client.get("/api/v1/market-data/quote", params={"symbol": "MSFT", "currency": "USD"})
    assert response.status_code == 200
    body = response.json()
    assert body["provenance"]["source_type"] == "cache"
    assert body["provenance"]["freshness"] == "cached"
    assert body["price"] == pytest.approx(310.0)

    with Session(get_engine()) as session:
        health = session.exec(
            select(ProviderHealth).where(ProviderHealth.provider_name == "alpha_vantage")
        ).first()
    assert health is not None
    assert health.status == "error"
    assert health.last_error_message is not None


def test_quota_exhausted_blocks_real_provider_and_falls_back_to_demo(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.put(
        "/api/v1/providers/alpha_vantage/configuration",
        json={"api_key": "fake-key", "enabled": True},
    )

    def _should_not_be_called(self: AlphaVantageProvider, symbol: str, currency: str) -> Quote:
        raise AssertionError("Real provider should not be called when quota is exhausted.")

    monkeypatch.setattr(AlphaVantageProvider, "get_latest_quote", _should_not_be_called)

    # The configuration PUT above already lazily created a ProviderHealth row (via
    # get_provider_statuses) — update it rather than inserting a duplicate.
    with Session(get_engine()) as session:
        health = session.exec(
            select(ProviderHealth).where(ProviderHealth.provider_name == "alpha_vantage")
        ).one()
        health.requests_today = 25  # == the documented free-tier daily quota
        session.add(health)
        session.commit()

    response = client.get(
        "/api/v1/market-data/quote", params={"symbol": DEMO_SYMBOL, "currency": "USD"}
    )
    assert response.status_code == 200
    assert response.json()["provenance"]["provider"] == "demo"


def test_provider_status_reports_quota_and_defaults(client: TestClient) -> None:
    response = client.get("/api/v1/providers")
    assert response.status_code == 200
    statuses = {s["provider_name"]: s for s in response.json()}
    assert statuses["alpha_vantage"]["daily_quota"] == 25
    assert statuses["alpha_vantage"]["enabled"] is False
    assert statuses["demo"]["enabled"] is True


def test_cache_stats_and_clear(client: TestClient) -> None:
    client.get("/api/v1/market-data/quote", params={"symbol": DEMO_SYMBOL, "currency": "USD"})
    # Demo-only responses are not cached (only real-provider fetches populate the cache) —
    # seed one directly to exercise stats/clear.
    with Session(get_engine()) as session:
        session.add(
            MarketDataPoint(
                symbol=DEMO_SYMBOL,
                data_type=MarketDataType.QUOTE,
                trading_date=datetime.now(UTC).date(),
                close=100.0,
                currency="USD",
                provider="alpha_vantage",
                source_type="api",
                freshness="eod",
                quality_score=0.9,
            )
        )
        session.commit()

    stats = client.get("/api/v1/providers/cache/stats")
    assert stats.status_code == 200
    assert stats.json()["total_points"] == 1

    cleared = client.post("/api/v1/providers/cache/clear")
    assert cleared.status_code == 200
    assert cleared.json()["cleared"] == 1

    stats_after = client.get("/api/v1/providers/cache/stats")
    assert stats_after.json()["total_points"] == 0


def test_connection_test_route_reports_failure_without_key(client: TestClient) -> None:
    response = client.post("/api/v1/providers/alpha_vantage/test")
    assert response.status_code == 200
    assert response.json()["ok"] is False
