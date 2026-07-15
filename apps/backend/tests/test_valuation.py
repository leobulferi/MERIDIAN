"""Position/dashboard valuation: honest not-computable states, known-value P&L."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

DEMO_SYMBOL = "AAPL"


def _setup_account(client: TestClient) -> tuple[int, int]:
    portfolio = client.post("/api/v1/portfolios", json={"name": "Val Portfolio"}).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts", json={"name": "A", "currency": "USD"}
    ).json()
    return portfolio["id"], account["id"]


def test_position_without_ticker_is_not_computable(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Private Fund",
            "asset_class": "fund",
            "current_value": 500,
            "quantity": 10,
            "total_cost": 500,
            "currency": "USD",
        },
    ).json()

    assert position["valuation"]["market_value"] is None
    assert position["valuation"]["not_computable_reason"] is not None


def test_position_with_demo_ticker_is_priced_with_known_pnl(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    quote = client.get(
        "/api/v1/market-data/quote", params={"symbol": DEMO_SYMBOL, "currency": "USD"}
    ).json()
    price = quote["price"]
    target_quantity = 10

    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": DEMO_SYMBOL,
            "current_value": target_quantity * price,
            # total_cost is the TOTAL amount paid for the whole position, not a per-share
            # price: 10 shares for a total of $1000 -> cost basis $100/share.
            "total_cost": target_quantity * 100,
            "currency": "USD",
        },
    ).json()

    assert position["quantity"] == pytest.approx(target_quantity, rel=1e-4)
    valuation = position["valuation"]
    assert valuation["market_value"] is not None
    assert valuation["provenance"]["freshness"] == "demo"
    # known relationship: market_value = quantity * market_price; pnl = market_value - cost_basis
    expected_market_value = target_quantity * valuation["market_price"]
    assert valuation["market_value"] == pytest.approx(expected_market_value, rel=1e-4)
    expected_cost_basis = target_quantity * 100
    assert valuation["unrealized_pnl"] == pytest.approx(
        expected_market_value - expected_cost_basis, rel=1e-3
    )


def test_total_cost_is_a_total_amount_not_a_per_share_price(client: TestClient) -> None:
    """Regression test for the reported bug: a user buys shares currently worth a total of
    200 and enters a *total* purchase cost of 180 (they paid less than today's value). Before
    the Phase 4.2 fix, the (then per-share) cost-basis field took 180 as a *per-share* price,
    multiplying it by the derived share count and producing a wildly wrong cost basis. It
    must now be divided by quantity to recover the correct per-share cost basis, so P&L
    reflects "paid 180 total, now worth 200 total" (+20), not some multiple of the share
    count.
    """
    _, account_id = _setup_account(client)
    quote = client.get(
        "/api/v1/market-data/quote", params={"symbol": DEMO_SYMBOL, "currency": "USD"}
    ).json()
    price = quote["price"]
    current_value = 200.0
    total_cost = 180.0

    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": DEMO_SYMBOL,
            "current_value": current_value,
            "total_cost": total_cost,
            "currency": "USD",
        },
    ).json()

    expected_quantity = current_value / price
    assert position["quantity"] == pytest.approx(expected_quantity, rel=1e-4)
    # Cost basis per share must be total_cost / quantity, NOT total_cost taken as-is per share.
    assert position["avg_cost"] == pytest.approx(total_cost / expected_quantity, rel=1e-4)

    valuation = position["valuation"]
    expected_market_value = expected_quantity * valuation["market_price"]
    assert valuation["market_value"] == pytest.approx(expected_market_value, rel=1e-4)
    # Total cost basis recovers exactly to 180, so P&L = market_value - 180.
    assert valuation["unrealized_pnl"] == pytest.approx(
        expected_market_value - total_cost, rel=1e-3
    )


def test_unsupported_asset_class_is_not_computable(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Some Collectible",
            "asset_class": "other",
            "ticker": "COLLECT1",
            "current_value": 500,
            "quantity": 1,
            "total_cost": 500,
            "currency": "USD",
        },
    ).json()

    assert position["valuation"]["market_value"] is None
    assert "unsupported_asset_class" in position["valuation"]["not_computable_reason"]


def test_dashboard_value_basis_market_price_when_all_positions_priced(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": DEMO_SYMBOL,
            "current_value": 500,
            "currency": "USD",
        },
    )

    dashboard = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert dashboard["value_basis"] == "market_price"
    assert dashboard["positions_with_market_data"] == 1
    assert dashboard["positions_without_market_data"] == 0


def test_dashboard_value_basis_partial_when_mixed(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": DEMO_SYMBOL,
            "current_value": 500,
            "currency": "USD",
        },
    )
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Fund",
            "asset_class": "fund",
            "current_value": 500,
            "quantity": 1,
            "total_cost": 500,
            "currency": "USD",
        },
    )

    dashboard = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert dashboard["value_basis"] == "partial_market_price"
    assert dashboard["positions_with_market_data"] == 1
    assert dashboard["positions_without_market_data"] == 1


def test_dashboard_value_basis_at_cost_when_no_positions_priced(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Fund",
            "asset_class": "fund",
            "current_value": 500,
            "quantity": 1,
            "total_cost": 500,
            "currency": "USD",
        },
    )

    dashboard = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert dashboard["value_basis"] == "at_cost_awaiting_market_data"
