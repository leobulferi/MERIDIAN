#!/usr/bin/env python3
"""Generates the committed DEMO market data fixtures under data/demo/market/.

Dev utility, run once (not part of the running app — `DemoProvider` only reads the
committed output). Deterministic: each symbol's price series is a seeded random walk
(seed = a stable hash of the symbol), so re-running this script reproduces byte-identical
output. Prices are entirely synthetic and are never presented as real historical data —
every value that reaches the API/UI through DemoProvider is labeled DEMO/SIMULATED.

Usage: python3 scripts/generate_demo_market_data.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MARKET_DIR = ROOT_DIR / "data" / "demo" / "market"
PRICES_DIR = MARKET_DIR / "prices"
TRADING_DAYS = 756  # ~3 years at ~252 trading days/year

INSTRUMENTS = [
    {"symbol": "AAPL", "name": "Apple Inc.", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 180.0, "annual_vol": 0.28},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 340.0, "annual_vol": 0.25},
    {"symbol": "GOOGL", "name": "Alphabet Inc. Class A", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 135.0, "annual_vol": 0.30},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 145.0, "annual_vol": 0.33},
    {"symbol": "TSLA", "name": "Tesla Inc.", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 250.0, "annual_vol": 0.55},
    {"symbol": "NVDA", "name": "NVIDIA Corporation", "asset_class": "equity", "currency": "USD", "exchange": "NASDAQ", "start_price": 450.0, "annual_vol": 0.45},
    {"symbol": "IWDA", "name": "iShares Core MSCI World UCITS ETF", "asset_class": "etf", "currency": "EUR", "exchange": "Borsa Italiana", "start_price": 85.0, "annual_vol": 0.16},
    {"symbol": "VWCE", "name": "Vanguard FTSE All-World UCITS ETF", "asset_class": "etf", "currency": "EUR", "exchange": "Borsa Italiana", "start_price": 105.0, "annual_vol": 0.16},
    {"symbol": "EIMI", "name": "iShares Core MSCI EM IMI UCITS ETF", "asset_class": "etf", "currency": "USD", "exchange": "London Stock Exchange", "start_price": 30.0, "annual_vol": 0.22},
    {"symbol": "AGGH", "name": "iShares Core Global Aggregate Bond UCITS ETF", "asset_class": "bond", "currency": "EUR", "exchange": "Borsa Italiana", "start_price": 4.8, "annual_vol": 0.06},
    # Italian equities (Phase 4.1) — Borsa Italiana, EUR, .MI-suffixed symbols matching
    # the real-world convention (see docs/DATA_PROVIDERS.md for real-provider coverage).
    {"symbol": "ENI.MI", "name": "Eni S.p.A.", "asset_class": "equity", "currency": "EUR", "exchange": "Borsa Italiana", "start_price": 14.2, "annual_vol": 0.26},
    {"symbol": "RACE.MI", "name": "Ferrari N.V.", "asset_class": "equity", "currency": "EUR", "exchange": "Borsa Italiana", "start_price": 380.0, "annual_vol": 0.24},
]

TRADING_DAYS_PER_YEAR = 252
DAILY_DRIFT = 0.00025  # mild long-run upward drift, ~6.5%/yr, typical of equity indices


def seed_for(symbol: str) -> int:
    digest = hashlib.sha256(symbol.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def business_days_ending_today(count: int) -> list[date]:
    days: list[date] = []
    cursor = date.today()
    while len(days) < count:
        if cursor.weekday() < 5:  # Mon-Fri
            days.append(cursor)
        cursor -= timedelta(days=1)
    return list(reversed(days))


def generate_series(symbol: str, start_price: float, annual_vol: float, dates: list[date]) -> list[dict[str, str]]:
    rng = random.Random(seed_for(symbol))
    daily_vol = annual_vol / (TRADING_DAYS_PER_YEAR**0.5)

    rows: list[dict[str, str]] = []
    close = start_price
    for day in dates:
        open_price = close * (1 + rng.gauss(0, daily_vol * 0.3))
        change = rng.gauss(DAILY_DRIFT, daily_vol)
        close = max(0.5, open_price * (1 + change))
        high = max(open_price, close) * (1 + abs(rng.gauss(0, daily_vol * 0.4)))
        low = min(open_price, close) * (1 - abs(rng.gauss(0, daily_vol * 0.4)))
        volume = int(rng.uniform(1_000_000, 20_000_000))
        rows.append(
            {
                "date": day.isoformat(),
                "open": f"{open_price:.2f}",
                "high": f"{high:.2f}",
                "low": f"{low:.2f}",
                "close": f"{close:.2f}",
                "volume": str(volume),
            }
        )
    return rows


def main() -> None:
    PRICES_DIR.mkdir(parents=True, exist_ok=True)
    dates = business_days_ending_today(TRADING_DAYS)

    instruments_out = []
    for spec in INSTRUMENTS:
        rows = generate_series(spec["symbol"], spec["start_price"], spec["annual_vol"], dates)
        csv_path = PRICES_DIR / f"{spec['symbol']}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["date", "open", "high", "low", "close", "volume"])
            writer.writeheader()
            writer.writerows(rows)
        instruments_out.append(
            {
                "symbol": spec["symbol"],
                "name": spec["name"],
                "asset_class": spec["asset_class"],
                "currency": spec["currency"],
                "exchange": spec["exchange"],
            }
        )
        print(f"wrote {csv_path.relative_to(ROOT_DIR)} ({len(rows)} rows)")

    (MARKET_DIR / "instruments.json").write_text(
        json.dumps({"instruments": instruments_out}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {(MARKET_DIR / 'instruments.json').relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
