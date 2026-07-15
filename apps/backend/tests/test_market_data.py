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
from meridian_backend.domain.schemas.market_data import HistorySchema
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


# --- Phase 4.1: exchange field, downsampling, top weekly gainers ---


def test_search_instruments_demo_includes_italian_listing_with_exchange(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/market-data/search", params={"q": "Eni"})
    assert response.status_code == 200
    body = response.json()
    assert any(r["symbol"] == "ENI.MI" and r["exchange"] == "Borsa Italiana" for r in body)


def test_search_instruments_demo_us_listing_has_exchange(client: TestClient) -> None:
    response = client.get("/api/v1/market-data/search", params={"q": "Apple"})
    assert response.status_code == 200
    body = response.json()
    assert any(r["symbol"] == "AAPL" and r["exchange"] == "NASDAQ" for r in body)


def test_history_route_downsamples_long_range_via_demo(client: TestClient) -> None:
    response = client.get(
        "/api/v1/market-data/history",
        params={"symbol": DEMO_SYMBOL, "currency": "USD", "days": 756},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["downsampled"] is True
    assert len(body["bars"]) < 756
    assert len(body["bars"]) <= 181  # MAX_CHART_POINTS + the always-kept exact last bar


def test_history_route_does_not_downsample_short_range(client: TestClient) -> None:
    response = client.get(
        "/api/v1/market-data/history",
        params={"symbol": DEMO_SYMBOL, "currency": "USD", "days": 30},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["downsampled"] is False
    assert len(body["bars"]) == 30


def test_downsample_helper_keeps_last_bar_exact_and_caps_points() -> None:
    from datetime import date, timedelta

    from meridian_backend.domain.schemas.market_data import OhlcvBarSchema
    from meridian_backend.domain.services.market_data_service import MAX_CHART_POINTS, _downsample

    bars = [
        OhlcvBarSchema(
            trading_date=date(2020, 1, 1) + timedelta(days=i),
            open=1.0,
            high=1.0,
            low=1.0,
            close=float(i),
            volume=1,
        )
        for i in range(500)
    ]

    sampled, downsampled = _downsample(bars)

    assert downsampled is True
    assert len(sampled) <= MAX_CHART_POINTS + 1
    assert sampled[-1].close == bars[-1].close


def test_downsample_helper_leaves_short_ranges_untouched() -> None:
    from datetime import date, timedelta

    from meridian_backend.domain.schemas.market_data import OhlcvBarSchema
    from meridian_backend.domain.services.market_data_service import _downsample

    bars = [
        OhlcvBarSchema(
            trading_date=date(2020, 1, 1) + timedelta(days=i),
            open=1.0,
            high=1.0,
            low=1.0,
            close=float(i),
            volume=1,
        )
        for i in range(30)
    ]

    sampled, downsampled = _downsample(bars)

    assert downsampled is False
    assert sampled == bars


def test_gainers_route_returns_ranked_results_on_demo_data(client: TestClient) -> None:
    response = client.get("/api/v1/market-data/gainers")
    assert response.status_code == 200
    body = response.json()
    assert 1 <= len(body["items"]) <= 10
    assert body["universe_size"] >= 8  # curated universe size (Phase 4.1)
    assert body["trading_days"] == 5
    changes = [item["change_pct"] for item in body["items"]]
    assert changes == sorted(changes, reverse=True)
    for item in body["items"]:
        assert item["provenance"]["freshness"] == "demo"


def test_gainers_known_value_ranking(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Known-value fixture: three synthetic symbols with an exact +10%/-10%/flat trailing
    change must rank WINNER > FLAT > LOSER with the exact percentages, regardless of the
    real curated universe or provider state.
    """
    import meridian_backend.domain.services.market_data_service as svc

    fixed_universe = [
        {"symbol": "WINNER", "name": "Winner Corp", "currency": "USD", "exchange": "NASDAQ"},
        {"symbol": "LOSER", "name": "Loser Corp", "currency": "USD", "exchange": "NASDAQ"},
        {"symbol": "FLAT", "name": "Flat Corp", "currency": "USD", "exchange": "NASDAQ"},
    ]
    monkeypatch.setattr(svc, "CURATED_GAINERS_UNIVERSE", fixed_universe)

    prices = {"WINNER": [100.0, 110.0], "LOSER": [100.0, 90.0], "FLAT": [100.0, 100.0]}

    def fake_get_history(session: Session, symbol: str, currency: str, days: int) -> HistorySchema:
        from datetime import date

        from meridian_backend.domain.schemas.market_data import OhlcvBarSchema, ProvenanceSchema

        bars = [
            OhlcvBarSchema(
                trading_date=date(2026, 1, i + 1), open=p, high=p, low=p, close=p, volume=1000
            )
            for i, p in enumerate(prices[symbol])
        ]
        return HistorySchema(
            symbol=symbol,
            currency=currency,
            bars=bars,
            provenance=ProvenanceSchema(
                provider="demo",
                source_type="fixture",
                symbol=symbol,
                market_timestamp=None,
                retrieved_at=datetime.now(UTC),
                freshness="demo",
                known_delay_seconds=None,
                quality_score=0.3,
                error=None,
            ),
        )

    monkeypatch.setattr(svc, "get_history", fake_get_history)

    response = client.get("/api/v1/market-data/gainers")
    assert response.status_code == 200
    body = response.json()

    assert [item["symbol"] for item in body["items"]] == ["WINNER", "FLAT", "LOSER"]
    assert body["items"][0]["change_pct"] == pytest.approx(10.0)
    assert body["items"][1]["change_pct"] == pytest.approx(0.0)
    assert body["items"][2]["change_pct"] == pytest.approx(-10.0)
    assert body["universe_size"] == 3


def test_gainers_universe_includes_a_tracked_instrument(client: TestClient) -> None:
    """An instrument the user actually added (with a ticker) must appear in the scanned
    universe even if it's not in the curated list.
    """
    from meridian_backend.domain.models import IdentifierType, Instrument, InstrumentIdentifier

    with Session(get_engine()) as session:
        instrument = Instrument(
            name="Totally Custom Corp",
            asset_class="equity",
            capability_status="full",
            currency="USD",
            exchange="NYSE",
        )
        session.add(instrument)
        session.flush()
        session.add(
            InstrumentIdentifier(
                instrument_id=instrument.id,
                id_type=IdentifierType.TICKER,
                value="CUSTOM_TICKER_XYZ",
            )
        )
        session.commit()

    response = client.get("/api/v1/market-data/gainers")
    assert response.status_code == 200
    # Not in demo fixtures, so it can't be priced — but it must count toward the universe.
    assert response.json()["universe_size"] >= 9
