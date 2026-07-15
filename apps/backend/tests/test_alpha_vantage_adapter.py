"""Alpha Vantage adapter: unit tests against a recorded response shape (captured from the
live calls documented in docs/DATA_PROVIDERS.md), so parsing logic is verified without
depending on network access or spending API quota on every test run.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx
import pytest

from meridian_backend.providers.alpha_vantage import AlphaVantageProvider
from meridian_backend.providers.base import FreshnessCategory, ProviderError, SourceType

# Recorded from the live GLOBAL_QUOTE call in docs/DATA_PROVIDERS.md (2026-07-12).
RECORDED_GLOBAL_QUOTE = {
    "Global Quote": {
        "01. symbol": "IBM",
        "02. open": "297.2600",
        "03. high": "298.7700",
        "04. low": "287.5000",
        "05. price": "287.5600",
        "06. volume": "3640089",
        "07. latest trading day": "2026-07-10",
        "08. previous close": "295.3000",
        "09. change": "-7.7400",
        "10. change percent": "-2.6211%",
    }
}

RECORDED_DAILY_SERIES = {
    "Meta Data": {"2. Symbol": "IBM"},
    "Time Series (Daily)": {
        "2026-07-10": {
            "1. open": "297.26",
            "2. high": "298.77",
            "3. low": "287.50",
            "4. close": "287.56",
            "6. volume": "3640089",
        },
        "2026-07-09": {
            "1. open": "285.83",
            "2. high": "297.28",
            "3. low": "284.43",
            "4. close": "295.30",
            "6. volume": "10841979",
        },
    },
}


class _FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._payload


class _FakeClient:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload
        self.last_params: dict[str, str] | None = None

    def get(self, url: str, params: dict[str, str]) -> _FakeResponse:
        self.last_params = params
        return _FakeResponse(self._payload)


def test_get_latest_quote_parses_recorded_response() -> None:
    fake_client = _FakeClient(RECORDED_GLOBAL_QUOTE)
    provider = AlphaVantageProvider(api_key="demo", client=fake_client)  # type: ignore[arg-type]

    quote = provider.get_latest_quote("IBM", "USD")

    assert quote.price == pytest.approx(287.56)
    assert quote.previous_close == pytest.approx(295.30)
    assert quote.change_pct == pytest.approx(-2.6211)
    assert quote.provenance.provider == "alpha_vantage"
    assert quote.provenance.source_type == SourceType.API
    assert quote.provenance.freshness == FreshnessCategory.EOD
    assert quote.provenance.market_timestamp is not None
    assert quote.provenance.market_timestamp.date() == date(2026, 7, 10)
    assert fake_client.last_params is not None
    assert fake_client.last_params["function"] == "GLOBAL_QUOTE"
    assert fake_client.last_params["apikey"] == "demo"


def test_get_daily_history_parses_recorded_response_sorted_ascending() -> None:
    fake_client = _FakeClient(RECORDED_DAILY_SERIES)
    provider = AlphaVantageProvider(api_key="demo", client=fake_client)  # type: ignore[arg-type]

    history = provider.get_daily_history("IBM", "USD", days=2)

    assert len(history.bars) == 2
    assert history.bars[0].trading_date == date(2026, 7, 9)
    assert history.bars[1].trading_date == date(2026, 7, 10)
    assert history.bars[1].close == pytest.approx(287.56)
    assert history.provenance.freshness == FreshnessCategory.EOD


def test_error_message_response_raises_provider_error() -> None:
    fake_client = _FakeClient({"Error Message": "Invalid API call."})
    provider = AlphaVantageProvider(api_key="bad-key", client=fake_client)  # type: ignore[arg-type]

    with pytest.raises(ProviderError):
        provider.get_latest_quote("NOTASYMBOL", "USD")


def test_rate_limit_note_response_raises_provider_error() -> None:
    fake_client = _FakeClient(
        {"Note": "Thank you for using Alpha Vantage! Our standard API rate limit is 25/day."}
    )
    provider = AlphaVantageProvider(api_key="demo", client=fake_client)  # type: ignore[arg-type]

    with pytest.raises(ProviderError, match="rate limit"):
        provider.get_latest_quote("IBM", "USD")


def test_missing_quote_data_raises_provider_error() -> None:
    fake_client = _FakeClient({"Global Quote": {}})
    provider = AlphaVantageProvider(api_key="demo", client=fake_client)  # type: ignore[arg-type]

    with pytest.raises(ProviderError):
        provider.get_latest_quote("IBM", "USD")


# Shape per Alpha Vantage's own documented SYMBOL_SEARCH examples (region field values
# are their own docs' examples — "United States"/"United Kingdom" — not a claim about
# Italy, which is UNVERIFIED; see docs/DATA_PROVIDERS.md Phase 4.1 section).
RECORDED_SYMBOL_SEARCH = {
    "bestMatches": [
        {
            "1. symbol": "IBM",
            "2. name": "International Business Machines",
            "3. type": "Equity",
            "4. region": "United States",
            "8. currency": "USD",
        },
        {
            "1. symbol": "TSCO.LON",
            "2. name": "Tesco PLC",
            "3. type": "Equity",
            "4. region": "United Kingdom",
            "8. currency": "GBP",
        },
    ]
}


def test_search_instruments_parses_region_as_exchange() -> None:
    fake_client = _FakeClient(RECORDED_SYMBOL_SEARCH)
    provider = AlphaVantageProvider(api_key="demo", client=fake_client)  # type: ignore[arg-type]

    results = provider.search_instruments("test")

    assert len(results) == 2
    assert results[0].symbol == "IBM"
    assert results[0].exchange == "United States"
    assert results[1].symbol == "TSCO.LON"
    assert results[1].exchange == "United Kingdom"
    assert results[1].currency == "GBP"


def test_network_error_raises_provider_error() -> None:
    class _RaisingClient:
        def get(self, url: str, params: dict[str, str]) -> None:
            raise httpx.ConnectError("simulated network failure")

    provider = AlphaVantageProvider(api_key="demo", client=_RaisingClient())  # type: ignore[arg-type]

    with pytest.raises(ProviderError):
        provider.get_latest_quote("IBM", "USD")
