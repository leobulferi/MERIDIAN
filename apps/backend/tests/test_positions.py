"""Manual position entry: known-value weighted-average merge, validation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _setup_account(client: TestClient) -> tuple[int, int]:
    portfolio = client.post(
        "/api/v1/portfolios", json={"name": "Manual Portfolio", "base_currency": "EUR"}
    ).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts",
        json={"name": "Manual Account", "currency": "EUR"},
    ).json()
    return portfolio["id"], account["id"]


def test_manual_position_entry_creates_position(client: TestClient) -> None:
    _, account_id = _setup_account(client)

    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Vanguard FTSE All-World",
            "asset_class": "etf",
            "isin": "IE00BK5BQT80",
            "quantity": 20,
            "avg_price": 100,
            "fees": 10,
            "currency": "EUR",
            "purchase_date": "2025-06-01",
        },
    )
    assert response.status_code == 201
    body = response.json()
    # avg_cost = avg_price + fees/quantity = 100 + 10/20 = 100.5
    assert body["quantity"] == pytest.approx(20)
    assert body["avg_cost"] == pytest.approx(100.5)
    assert body["instrument"]["asset_class"] == "etf"
    assert body["instrument"]["capability_status"] == "full"


def test_manual_position_entry_merges_with_existing(client: TestClient) -> None:
    _, account_id = _setup_account(client)

    first = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": "AAPL",
            "quantity": 10,
            "avg_price": 150,
            "fees": 0,
            "currency": "EUR",
        },
    ).json()

    # Second entry for the same instrument (matched by ticker) merges via weighted average:
    # total_cost = 10*150 + (5*160 + 5) = 1500 + 805 = 2305; qty = 15; avg_cost = 2305/15
    second = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": "AAPL",
            "quantity": 5,
            "avg_price": 160,
            "fees": 5,
            "currency": "EUR",
        },
    )
    assert second.status_code == 201
    body = second.json()
    assert body["id"] == first["id"]
    assert body["quantity"] == pytest.approx(15)
    assert body["avg_cost"] == pytest.approx(2305 / 15)


def test_manual_position_rejects_non_positive_quantity(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Bad Instrument",
            "asset_class": "equity",
            "quantity": 0,
            "avg_price": 10,
            "currency": "EUR",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_manual_position_requires_instrument_reference(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={"account_id": account_id, "quantity": 1, "avg_price": 10, "currency": "EUR"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "instrument_required"
