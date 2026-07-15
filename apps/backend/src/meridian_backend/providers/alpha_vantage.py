"""Alpha Vantage adapter — VERIFIED this session against live endpoints (see
docs/DATA_PROVIDERS.md for the exact requests/responses and documentation citations).
Free tier: 25 requests/day, no realtime/delayed entitlement, so every response here is
categorized EOD — never REALTIME or DELAYED, which would be false on this tier.

Symbols are passed through to Alpha Vantage verbatim (e.g. an exchange-suffixed symbol
like "RACE.MI" for Ferrari on Borsa Italiana) — this adapter does zero symbol
normalization. Whether Alpha Vantage's free tier actually serves Borsa Italiana data is
UNVERIFIED (see docs/DATA_PROVIDERS.md's Phase 4.1 section): their documented examples
cover UK/Germany/Canada/India/China exchanges but not Italy specifically, and no live key
was available this session to test `.MI` symbols directly. If Alpha Vantage rejects a
`.MI` symbol, the normal `ProviderError` → fallback-chain path handles it exactly like
any other unsupported symbol — no special-casing needed here.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import httpx

from meridian_backend.providers.base import FreshnessCategory as Freshness
from meridian_backend.providers.base import (
    HistoryResult,
    InstrumentSearchResult,
    OhlcvBar,
    Provenance,
    ProviderError,
    Quote,
    SourceType,
    utcnow,
)

BASE_URL = "https://www.alphavantage.co/query"
# Kept short deliberately: valuation may call this once per position sequentially
# (Low Resource Mode, CLAUDE.md §3) — a slow/unreachable network should fail fast into
# the cache/demo fallback rather than stall the whole dashboard for N x this timeout.
REQUEST_TIMEOUT_SECONDS = 5.0


class AlphaVantageProvider:
    name = "alpha_vantage"

    def __init__(self, api_key: str, *, client: httpx.Client | None = None) -> None:
        self.api_key = api_key
        self._client = client or httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS)

    def _get(self, params: dict[str, str]) -> dict[str, Any]:
        try:
            response = self._client.get(BASE_URL, params={**params, "apikey": self.api_key})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Alpha Vantage request failed: {exc}") from exc

        body: dict[str, Any] = response.json()
        if "Error Message" in body:
            raise ProviderError(f"Alpha Vantage error: {body['Error Message']}")
        if "Note" in body:  # rate-limit notice, returned with HTTP 200
            raise ProviderError(f"Alpha Vantage rate limit: {body['Note']}")
        if "Information" in body:  # e.g. invalid/demo key beyond its allowed symbols
            raise ProviderError(f"Alpha Vantage info/error: {body['Information']}")
        return body

    def _provenance(
        self, symbol: str, market_timestamp: datetime | None, error: str | None = None
    ) -> Provenance:
        return Provenance(
            provider=self.name,
            source_type=SourceType.API,
            symbol=symbol,
            market_timestamp=market_timestamp,
            retrieved_at=utcnow(),
            freshness=Freshness.EOD,
            known_delay_seconds=None,  # EOD: "delay" isn't a fixed number, it's end-of-day-only
            quality_score=0.9,
            error=error,
        )

    def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        body = self._get({"function": "SYMBOL_SEARCH", "keywords": query})
        matches = body.get("bestMatches", [])
        results = []
        for match in matches:
            symbol = match.get("1. symbol", "")
            results.append(
                InstrumentSearchResult(
                    symbol=symbol,
                    name=match.get("2. name", symbol),
                    asset_class=_map_asset_class(match.get("3. type", "")),
                    currency=match.get("8. currency", "USD"),
                    provenance=self._provenance(symbol, None),
                    # "4. region" is Alpha Vantage's own documented field (e.g. "United
                    # States", "Italy") — passed through verbatim, never inferred from the
                    # symbol suffix ourselves.
                    exchange=match.get("4. region") or None,
                )
            )
        return results

    def get_latest_quote(self, symbol: str, currency: str) -> Quote:
        body = self._get({"function": "GLOBAL_QUOTE", "symbol": symbol})
        payload = body.get("Global Quote", {})
        if not payload or "05. price" not in payload:
            raise ProviderError(f"No quote data returned for '{symbol}'.")

        price = float(payload["05. price"])
        previous_close = (
            float(payload["08. previous close"]) if payload.get("08. previous close") else None
        )
        change_pct_raw = payload.get("10. change percent", "").rstrip("%")
        change_pct = float(change_pct_raw) if change_pct_raw else None
        trading_day = payload.get("07. latest trading day")
        market_timestamp = datetime.fromisoformat(trading_day) if trading_day else None

        return Quote(
            symbol=symbol,
            price=price,
            currency=currency,
            previous_close=previous_close,
            change_pct=change_pct,
            provenance=self._provenance(symbol, market_timestamp),
        )

    def get_daily_history(self, symbol: str, currency: str, days: int) -> HistoryResult:
        body = self._get(
            {
                "function": "TIME_SERIES_DAILY_ADJUSTED",
                "symbol": symbol,
                "outputsize": "full" if days > 100 else "compact",
            }
        )
        series = body.get("Time Series (Daily)", {})
        if not series:
            raise ProviderError(f"No daily history returned for '{symbol}'.")

        sorted_dates = sorted(series.keys())[-days:] if days > 0 else sorted(series.keys())
        bars = [
            OhlcvBar(
                trading_date=date.fromisoformat(d),
                open=float(series[d]["1. open"]),
                high=float(series[d]["2. high"]),
                low=float(series[d]["3. low"]),
                close=float(series[d]["4. close"]),
                volume=int(series[d]["6. volume"]),
            )
            for d in sorted_dates
        ]
        latest_timestamp = datetime.fromisoformat(sorted_dates[-1]) if sorted_dates else None

        return HistoryResult(
            symbol=symbol,
            currency=currency,
            bars=bars,
            provenance=self._provenance(symbol, latest_timestamp),
        )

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


def _map_asset_class(alpha_vantage_type: str) -> str:
    mapping = {
        "Equity": "equity",
        "ETF": "etf",
        "Mutual Fund": "fund",
    }
    return mapping.get(alpha_vantage_type, "other")
