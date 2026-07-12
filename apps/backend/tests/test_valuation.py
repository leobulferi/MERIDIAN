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
            "quantity": 10,
            "avg_price": 50,
            "currency": "USD",
        },
    ).json()

    assert position["valuation"]["market_value"] is None
    assert position["valuation"]["not_computable_reason"] is not None


def test_position_with_demo_ticker_is_priced_with_known_pnl(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": DEMO_SYMBOL,
            "quantity": 10,
            "avg_price": 100,
            "fees": 0,
            "currency": "USD",
        },
    ).json()

    valuation = position["valuation"]
    assert valuation["market_value"] is not None
    assert valuation["provenance"]["freshness"] == "demo"
    # known relationship: market_value = quantity * market_price; pnl = market_value - cost_basis
    expected_market_value = 10 * valuation["market_price"]
    assert valuation["market_value"] == pytest.approx(expected_market_value)
    assert valuation["unrealized_pnl"] == pytest.approx(expected_market_value - 1000)


def test_unsupported_asset_class_is_not_computable(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Some Collectible",
            "asset_class": "other",
            "ticker": "COLLECT1",
            "quantity": 1,
            "avg_price": 500,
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
            "quantity": 5,
            "avg_price": 100,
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
            "quantity": 5,
            "avg_price": 100,
            "currency": "USD",
        },
    )
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Fund",
            "asset_class": "fund",
            "quantity": 1,
            "avg_price": 500,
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
            "quantity": 1,
            "avg_price": 500,
            "currency": "USD",
        },
    )

    dashboard = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert dashboard["value_basis"] == "at_cost_awaiting_market_data"
