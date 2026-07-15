"""Known-value cost-basis fixtures (multiple buys, partial sell, fees) and the two hard
invariants: oversell rejected, negative cash rejected. Hand-computed expected values are
documented inline per CLAUDE.md §7.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models import AuditEvent


def _setup_account(client: TestClient) -> tuple[int, int, int]:
    """Returns (portfolio_id, account_id, instrument_id)."""
    portfolio = client.post(
        "/api/v1/portfolios", json={"name": "Test Portfolio", "base_currency": "EUR"}
    ).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts",
        json={"name": "Test Account", "currency": "EUR"},
    ).json()
    instrument = client.post(
        "/api/v1/instruments",
        json={"name": "Test ETF", "asset_class": "etf", "currency": "EUR", "ticker": "TST"},
    ).json()
    return portfolio["id"], account["id"], instrument["id"]


def test_deposit_then_buy_computes_cost_basis_and_cash(client: TestClient) -> None:
    _, account_id, instrument_id = _setup_account(client)

    deposit = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 10000,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )
    assert deposit.status_code == 201
    assert deposit.json()["amount"] == 10000

    # BUY 10 @ 100 + 5 fees -> avg_cost = (10*100 + 5) / 10 = 100.5, cash -= 1005
    buy1 = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "buy",
            "quantity": 10,
            "price": 100,
            "fees": 5,
            "currency": "EUR",
            "transacted_at": "2026-01-02",
        },
    )
    assert buy1.status_code == 201
    assert buy1.json()["amount"] == pytest.approx(-1005)

    positions = client.get("/api/v1/positions", params={"account_id": account_id}).json()["items"]
    assert len(positions) == 1
    assert positions[0]["quantity"] == pytest.approx(10)
    assert positions[0]["avg_cost"] == pytest.approx(100.5)


def test_multiple_buys_then_partial_sell_known_value(client: TestClient) -> None:
    _, account_id, instrument_id = _setup_account(client)
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 10000,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )

    # BUY 10 @ 100 + 5 fees -> total_cost=1005, avg_cost=100.5
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "buy",
            "quantity": 10,
            "price": 100,
            "fees": 5,
            "currency": "EUR",
            "transacted_at": "2026-01-02",
        },
    )
    # BUY 5 @ 110 + 2 fees -> this buy's cost = 552; combined:
    # total_cost = 10*100.5 + 552 = 1005 + 552 = 1557; qty = 15; avg_cost = 1557/15 = 103.8
    buy2 = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "buy",
            "quantity": 5,
            "price": 110,
            "fees": 2,
            "currency": "EUR",
            "transacted_at": "2026-01-03",
        },
    )
    assert buy2.status_code == 201

    positions = client.get("/api/v1/positions", params={"account_id": account_id}).json()["items"]
    assert positions[0]["quantity"] == pytest.approx(15)
    assert positions[0]["avg_cost"] == pytest.approx(103.8)

    # SELL 6 @ 120 - 3 fees -> proceeds = 720 - 3 = 717; qty -> 9; avg_cost UNCHANGED (103.8)
    sell = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "sell",
            "quantity": 6,
            "price": 120,
            "fees": 3,
            "currency": "EUR",
            "transacted_at": "2026-01-04",
        },
    )
    assert sell.status_code == 201
    assert sell.json()["amount"] == pytest.approx(717)

    positions = client.get("/api/v1/positions", params={"account_id": account_id}).json()["items"]
    assert positions[0]["quantity"] == pytest.approx(9)
    assert positions[0]["avg_cost"] == pytest.approx(103.8)

    # Cash: 10000 - 1005 - 552 + 717 = 9160 — confirmed by withdrawing exactly that amount.
    exact_withdrawal = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "withdrawal",
            "amount": 9160,
            "currency": "EUR",
            "transacted_at": "2026-01-05",
        },
    )
    assert exact_withdrawal.status_code == 201


def test_oversell_is_rejected(client: TestClient) -> None:
    _, account_id, instrument_id = _setup_account(client)
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 10000,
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

    oversell = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "sell",
            "quantity": 100,
            "price": 100,
            "currency": "EUR",
            "transacted_at": "2026-01-03",
        },
    )
    assert oversell.status_code == 400
    assert oversell.json()["error"]["code"] == "oversell"

    # Position must be unchanged after the rejected sell.
    positions = client.get("/api/v1/positions", params={"account_id": account_id}).json()["items"]
    assert positions[0]["quantity"] == pytest.approx(10)


def test_negative_cash_rejected_unless_allowed(client: TestClient) -> None:
    portfolio = client.post(
        "/api/v1/portfolios", json={"name": "Test Portfolio", "base_currency": "EUR"}
    ).json()
    strict_account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts",
        json={"name": "Strict", "currency": "EUR", "allow_negative_cash": False},
    ).json()
    lenient_account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts",
        json={"name": "Lenient", "currency": "EUR", "allow_negative_cash": True},
    ).json()

    withdrawal_payload = {
        "type": "withdrawal",
        "amount": 500,
        "currency": "EUR",
        "transacted_at": "2026-01-01",
    }

    rejected = client.post(
        "/api/v1/transactions", json={**withdrawal_payload, "account_id": strict_account["id"]}
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "negative_cash"

    allowed = client.post(
        "/api/v1/transactions", json={**withdrawal_payload, "account_id": lenient_account["id"]}
    )
    assert allowed.status_code == 201
    assert allowed.json()["amount"] == pytest.approx(-500)


def test_dividend_fee_deposit_withdrawal_cash_effects(client: TestClient) -> None:
    _, account_id, _instrument_id = _setup_account(client)

    for txn_type, amount, expected_sign in (
        ("deposit", 1000, 1),
        ("dividend", 20, 1),
        ("fee", 5, -1),
        ("withdrawal", 100, -1),
    ):
        response = client.post(
            "/api/v1/transactions",
            json={
                "account_id": account_id,
                "type": txn_type,
                "amount": amount,
                "currency": "EUR",
                "transacted_at": "2026-01-01",
            },
        )
        assert response.status_code == 201
        assert response.json()["amount"] == pytest.approx(expected_sign * amount)

    # Net cash: +1000 +20 -5 -100 = 915 — verified via a withdrawal at the edge.
    edge = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "withdrawal",
            "amount": 915,
            "currency": "EUR",
            "transacted_at": "2026-01-02",
        },
    )
    assert edge.status_code == 201

    over_edge = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "withdrawal",
            "amount": 0.01,
            "currency": "EUR",
            "transacted_at": "2026-01-03",
        },
    )
    assert over_edge.status_code == 400
    assert over_edge.json()["error"]["code"] == "negative_cash"


def test_transaction_creation_writes_audit_event(client: TestClient) -> None:
    _, account_id, _instrument_id = _setup_account(client)
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 100,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )

    with Session(get_engine()) as session:
        events = session.exec(
            select(AuditEvent).where(AuditEvent.event_type == "transaction_created")
        ).all()
    assert len(events) == 1
    details = json.loads(events[0].details_json)
    assert details["type"] == "deposit"
    assert details["amount"] == pytest.approx(100)


def test_buy_without_instrument_rejected(client: TestClient) -> None:
    _, account_id, _ = _setup_account(client)
    response = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "buy",
            "quantity": 1,
            "price": 100,
            "currency": "EUR",
            "transacted_at": "2026-01-01",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "instrument_required"


def test_oversell_is_rejected_with_fractional_holding(client: TestClient) -> None:
    """Phase 4.1: the oversell invariant must hold exactly for fractional quantities, not
    just whole shares — selling even a hair more than a 1.5-share holding is rejected.
    """
    _, account_id, instrument_id = _setup_account(client)
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 1000,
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
            "quantity": 1.5,
            "price": 200,
            "fees": 0,
            "currency": "EUR",
            "transacted_at": "2026-01-02",
        },
    )

    oversell = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "sell",
            "quantity": 1.6,
            "price": 200,
            "currency": "EUR",
            "transacted_at": "2026-01-03",
        },
    )
    assert oversell.status_code == 400
    assert oversell.json()["error"]["code"] == "oversell"

    # Selling exactly the fractional holding must succeed.
    exact_sell = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "instrument_id": instrument_id,
            "type": "sell",
            "quantity": 1.5,
            "price": 210,
            "currency": "EUR",
            "transacted_at": "2026-01-04",
        },
    )
    assert exact_sell.status_code == 201

    positions = client.get("/api/v1/positions", params={"account_id": account_id}).json()["items"]
    assert positions[0]["quantity"] == pytest.approx(0)
