"""Manual position entry: known-value weighted-average merge, validation, value-based
(fractional-share) entry math (Phase 4.1).
"""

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
    """No ticker on file (ISIN-only) -> no live price -> manual quantity fallback path;
    avg_price is used as-is for the cost basis (no fee-folding in the new flow).
    """
    _, account_id = _setup_account(client)

    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Vanguard FTSE All-World",
            "asset_class": "etf",
            "isin": "IE00BK5BQT80",
            "current_value": 2000,
            "quantity": 20,
            "avg_price": 100,
            "currency": "EUR",
            "purchase_date": "2025-06-01",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(20)
    assert body["avg_cost"] == pytest.approx(100)
    assert body["instrument"]["asset_class"] == "etf"
    assert body["instrument"]["capability_status"] == "full"


def test_manual_position_entry_merges_with_existing(client: TestClient) -> None:
    _, account_id = _setup_account(client)

    first = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Untracked Fund",
            "asset_class": "fund",
            "isin": "IE00UNTRACKED1",
            "current_value": 1500,
            "quantity": 10,
            "avg_price": 150,
            "currency": "EUR",
        },
    ).json()

    # Second entry for the same instrument (matched by ISIN) merges via weighted average:
    # total_cost = 10*150 + 5*160 = 1500 + 800 = 2300; qty = 15; avg_cost = 2300/15
    second = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Untracked Fund",
            "asset_class": "fund",
            "isin": "IE00UNTRACKED1",
            "current_value": 800,
            "quantity": 5,
            "avg_price": 160,
            "currency": "EUR",
        },
    )
    assert second.status_code == 201
    body = second.json()
    assert body["id"] == first["id"]
    assert body["quantity"] == pytest.approx(15)
    assert body["avg_cost"] == pytest.approx(2300 / 15)


def test_manual_position_rejects_non_positive_current_value(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Bad Instrument",
            "asset_class": "equity",
            "current_value": 0,
            "quantity": 1,
            "currency": "EUR",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_manual_position_rejects_non_positive_quantity_when_provided(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Bad Instrument",
            "asset_class": "equity",
            "current_value": 100,
            "quantity": 0,
            "currency": "EUR",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_manual_position_requires_instrument_reference(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={"account_id": account_id, "current_value": 100, "quantity": 1, "currency": "EUR"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "instrument_required"


def test_manual_position_without_live_price_and_without_quantity_asks_for_manual_entry(
    client: TestClient,
) -> None:
    """Phase 4.1 acceptance criterion: if no live price is available, Meridian must not
    silently guess a quantity — it must explain and let the frontend prompt for a manual
    quantity instead.
    """
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Private Fund",
            "asset_class": "fund",
            "current_value": 500,
            "currency": "EUR",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "no_live_price_manual_quantity_required"


def test_manual_position_value_based_entry_supports_fractional_shares(
    client: TestClient,
) -> None:
    """500 / (implied per-share price of 400) -> 1.25 fractional shares, exact."""
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Untracked High-Priced Stock",
            "asset_class": "equity",
            "isin": "IE00FRACTIONAL1",
            "current_value": 500,
            "quantity": 1.25,
            "currency": "EUR",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(1.25)
    # No avg_price given -> current_value doubles as the cost basis: 500 / 1.25 = 400.
    assert body["avg_cost"] == pytest.approx(400.0)


def test_manual_position_optional_avg_price_sets_true_historical_cost_basis(
    client: TestClient,
) -> None:
    _, account_id = _setup_account(client)
    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Untracked Stock With History",
            "asset_class": "equity",
            "isin": "IE00WITHHISTORY1",
            "current_value": 500,
            "quantity": 2,
            "avg_price": 210,
            "currency": "EUR",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(2)
    # avg_price given explicitly -> used as-is, NOT derived from current_value/quantity (250).
    assert body["avg_cost"] == pytest.approx(210.0)
