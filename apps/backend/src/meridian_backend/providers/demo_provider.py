"""Deterministic demo provider: reads the committed fixtures under
`data/demo/market/` (generated once by `scripts/generate_demo_market_data.py`). Always
available — the last link in the fallback chain — and every response is labeled
`FreshnessCategory.DEMO`/`SIMULATED`; nothing it returns is ever mistaken for a real
market price (CLAUDE.md §2/§4).
"""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from functools import lru_cache

from meridian_backend.config import ROOT_DIR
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

MARKET_DIR = ROOT_DIR / "data" / "demo" / "market"


@lru_cache
def _load_instruments() -> dict[str, dict[str, str]]:
    data = json.loads((MARKET_DIR / "instruments.json").read_text(encoding="utf-8"))
    return {row["symbol"]: row for row in data["instruments"]}


@lru_cache
def _load_prices(symbol: str) -> list[dict[str, str]]:
    path = MARKET_DIR / "prices" / f"{symbol}.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class DemoProvider:
    name = "demo"

    def _provenance(self, symbol: str, market_timestamp: datetime | None) -> Provenance:
        return Provenance(
            provider=self.name,
            source_type=SourceType.FIXTURE,
            symbol=symbol,
            market_timestamp=market_timestamp,
            retrieved_at=utcnow(),
            freshness=Freshness.DEMO,
            known_delay_seconds=None,
            quality_score=0.3,  # deliberately low — this is synthetic, not real
        )

    def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        query_lower = query.strip().lower()
        results = []
        for symbol, row in _load_instruments().items():
            if (
                query_lower
                and query_lower not in symbol.lower()
                and query_lower not in row["name"].lower()
            ):
                continue
            results.append(
                InstrumentSearchResult(
                    symbol=symbol,
                    name=row["name"],
                    asset_class=row["asset_class"],
                    currency=row["currency"],
                    provenance=self._provenance(symbol, None),
                    exchange=row.get("exchange"),
                )
            )
        return results

    def get_latest_quote(self, symbol: str, currency: str) -> Quote:
        rows = _load_prices(symbol)
        if not rows:
            raise ProviderError(f"No demo data for symbol '{symbol}'.")
        latest = rows[-1]
        previous = rows[-2] if len(rows) > 1 else None
        price = float(latest["close"])
        previous_close = float(previous["close"]) if previous else None
        change_pct = ((price - previous_close) / previous_close * 100) if previous_close else None
        return Quote(
            symbol=symbol,
            price=price,
            currency=currency,
            previous_close=previous_close,
            change_pct=change_pct,
            provenance=self._provenance(symbol, datetime.fromisoformat(latest["date"])),
            exchange=_load_instruments().get(symbol, {}).get("exchange"),
        )

    def get_daily_history(self, symbol: str, currency: str, days: int) -> HistoryResult:
        rows = _load_prices(symbol)
        if not rows:
            raise ProviderError(f"No demo data for symbol '{symbol}'.")
        window = rows[-days:] if days > 0 else rows
        bars = [
            OhlcvBar(
                trading_date=date.fromisoformat(row["date"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=int(row["volume"]),
            )
            for row in window
        ]
        latest_date = datetime.fromisoformat(window[-1]["date"]) if window else None
        return HistoryResult(
            symbol=symbol,
            currency=currency,
            bars=bars,
            provenance=self._provenance(symbol, latest_date),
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


def known_demo_symbols() -> frozenset[str]:
    return frozenset(_load_instruments().keys())
