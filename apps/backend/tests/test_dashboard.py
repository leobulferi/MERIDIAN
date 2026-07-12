"""Dashboard aggregation: empty state, known-value totals, honest mixed-currency handling."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_dashboard_empty_state(client: TestClient) -> None:
    portfolio_id = client.post("/api/v1/portfolios", json={"name": "Empty"}).json()["id"]
    response = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["has_data"] is False
    assert body["total_in_base_currency"] == 0
    assert body["value_basis"] == "at_cost_awaiting_market_data"
    assert body["recent_transactions"] == []


def test_dashboard_known_value_totals(client: TestClient) -> None:
    portfolio_id = client.post(
        "/api/v1/portfolios", json={"name": "Real", "base_currency": "EUR"}
    ).json()["id"]
    account_id = client.post(
        f"/api/v1/portfolios/{portfolio_id}/accounts", json={"name": "A", "currency": "EUR"}
    ).json()["id"]
    instrument_id = client.post(
        "/api/v1/instruments", json={"name": "ETF", "asset_class": "etf", "currency": "EUR"}
    ).json()["id"]

    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 5000,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "buy",
            "quantity": 10,
            "price": 100,
            "fees": 0,
            "currency": "EUR",
            "transacted_at": "2026-01-02",
        },
    )
    # cash = 5000 - 1000 = 4000; invested = 1000; total = 5000

    body = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert body["has_data"] is True
    assert body["total_in_base_currency"] == pytest.approx(5000)
    assert body["total_in_base_currency_note"] is None
    invested = {c["currency"]: c["amount"] for c in body["total_invested_by_currency"]}
    assert invested["EUR"] == pytest.approx(1000)
    cash = {c["currency"]: c["amount"] for c in body["cash_by_currency"]}
    assert cash["EUR"] == pytest.approx(4000)
    allocation = {a["label"]: a["pct"] for a in body["allocation_by_asset_class"]}
    assert allocation["etf"] == pytest.approx(100)
    assert len(body["recent_transactions"]) == 2


def test_dashboard_mixed_currency_total_is_not_fabricated(client: TestClient) -> None:
    portfolio_id = client.post(
        "/api/v1/portfolios", json={"name": "Mixed", "base_currency": "EUR"}
    ).json()["id"]
    account_id = client.post(
        f"/api/v1/portfolios/{portfolio_id}/accounts", json={"name": "A", "currency": "USD"}
    ).json()["id"]

    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 100,
            "currency": "USD",
            "transacted_at": "2026-01-01",
        },
    )

    body = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert body["total_in_base_currency"] is None
    assert "not_computable" in body["total_in_base_currency_note"]


def test_dashboard_goal_progress_known_value(client: TestClient) -> None:
    portfolio_id = client.post("/api/v1/portfolios", json={"name": "Goals"}).json()["id"]
    account_id = client.post(
        f"/api/v1/portfolios/{portfolio_id}/accounts", json={"name": "A", "currency": "EUR"}
    ).json()["id"]
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 2500,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )
    client.post("/api/v1/goals", json={"name": "Target", "target_amount": 10000})

    body = client.get(f"/api/v1/portfolios/{portfolio_id}/dashboard").json()
    assert body["goal_progress"][0]["pct"] == pytest.approx(25.0)
