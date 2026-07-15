"""Manual position entry: known-value weighted-average merge, validation, value-based
(fractional-share) entry math (Phase 4.1); edit and delete (Phase 4.2).
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models import AuditEvent, Position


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
    `total_cost` is the TOTAL amount paid for the whole position, so cost basis per unit
    is total_cost / quantity, NOT total_cost taken as-is (Phase 4.2 bugfix).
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
            "total_cost": 1900,
            "currency": "EUR",
            "purchase_date": "2025-06-01",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(20)
    assert body["avg_cost"] == pytest.approx(1900 / 20)
    assert body["instrument"]["asset_class"] == "etf"
    assert body["instrument"]["capability_status"] == "full"


def test_manual_position_total_cost_is_not_treated_as_per_share_price(client: TestClient) -> None:
    """Exact bug report: buying shares currently worth 1000 total with a total purchase
    cost of 950 must NOT be treated as 950-per-share (which would have produced an absurd
    950*quantity cost basis under the old avg_price semantics).
    """
    _, account_id = _setup_account(client)

    response = client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Bug Report Fund",
            "asset_class": "fund",
            "isin": "IE00BUGREPORT1",
            "current_value": 1000,
            "quantity": 10,
            "total_cost": 950,
            "currency": "EUR",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(10)
    assert body["avg_cost"] == pytest.approx(95.0)  # 950 / 10, not 950
    assert body["avg_cost"] * body["quantity"] == pytest.approx(950.0)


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
            "total_cost": 1500,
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
            "total_cost": 800,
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
    # No total_cost given -> current_value doubles as the cost basis: 500 / 1.25 = 400.
    assert body["avg_cost"] == pytest.approx(400.0)


def test_manual_position_optional_total_cost_sets_true_historical_cost_basis(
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
            "total_cost": 420,
            "currency": "EUR",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["quantity"] == pytest.approx(2)
    # total_cost given explicitly -> divided by quantity for per-unit cost basis (210), NOT
    # derived from current_value/quantity (250) and NOT used as-is per share (420).
    assert body["avg_cost"] == pytest.approx(210.0)


def _create_manual_position(
    client: TestClient,
    account_id: int,
    *,
    isin: str,
    current_value: float,
    quantity: float,
    total_cost: float | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "account_id": account_id,
        "instrument_name": f"Edit Test Fund {isin}",
        "asset_class": "fund",
        "isin": isin,
        "current_value": current_value,
        "quantity": quantity,
        "currency": "EUR",
    }
    if total_cost is not None:
        payload["total_cost"] = total_cost
    response = client.post("/api/v1/positions", json=payload)
    assert response.status_code == 201
    return dict(response.json())


def test_update_position_current_value_recomputes_quantity_and_cost(client: TestClient) -> None:
    """Editing reuses the same value-based rules as creation: supplying a new current_value
    (+ manual quantity, since this instrument has no live price) and total_cost re-resolves
    quantity and cost basis exactly like a fresh create — without duplicating the position.
    """
    _, account_id = _setup_account(client)
    position = _create_manual_position(
        client, account_id, isin="IE00EDIT001", current_value=1000, quantity=10, total_cost=900
    )
    other = _create_manual_position(
        client, account_id, isin="IE00EDIT002", current_value=500, quantity=5, total_cost=450
    )

    response = client.put(
        f"/api/v1/positions/{position['id']}",
        json={"current_value": 1200, "quantity": 12, "total_cost": 1080},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == position["id"]
    assert body["quantity"] == pytest.approx(12)
    assert body["avg_cost"] == pytest.approx(1080 / 12)

    # The other position is untouched (no side effects).
    unchanged = client.get(f"/api/v1/positions/{other['id']}").json()
    assert unchanged["quantity"] == pytest.approx(5)
    assert unchanged["avg_cost"] == pytest.approx(90.0)


def test_update_position_total_cost_only_recomputes_cost_basis(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = _create_manual_position(
        client, account_id, isin="IE00EDIT003", current_value=1000, quantity=10, total_cost=900
    )

    response = client.put(f"/api/v1/positions/{position['id']}", json={"total_cost": 950})
    assert response.status_code == 200
    body = response.json()
    assert body["quantity"] == pytest.approx(10)  # unchanged
    assert body["avg_cost"] == pytest.approx(95.0)  # 950 / 10


def test_update_position_quantity_only_corrects_share_count(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = _create_manual_position(
        client, account_id, isin="IE00EDIT004", current_value=1000, quantity=10, total_cost=900
    )

    response = client.put(f"/api/v1/positions/{position['id']}", json={"quantity": 8})
    assert response.status_code == 200
    body = response.json()
    assert body["quantity"] == pytest.approx(8)
    assert body["avg_cost"] == pytest.approx(90.0)  # unchanged


def test_update_position_reassigns_account(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    other_account = client.post(
        f"/api/v1/portfolios/{portfolio_id}/accounts",
        json={"name": "Other Account", "currency": "EUR"},
    ).json()
    position = _create_manual_position(
        client, account_id, isin="IE00EDIT005", current_value=1000, quantity=10, total_cost=900
    )

    response = client.put(
        f"/api/v1/positions/{position['id']}", json={"account_id": other_account["id"]}
    )
    assert response.status_code == 200
    assert response.json()["account_id"] == other_account["id"]

    original_account_positions = client.get(
        "/api/v1/positions", params={"account_id": account_id}
    ).json()
    assert original_account_positions["total"] == 0
    new_account_positions = client.get(
        "/api/v1/positions", params={"account_id": other_account["id"]}
    ).json()
    assert new_account_positions["total"] == 1


def test_update_position_rejects_reassignment_into_existing_conflict(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position_a = _create_manual_position(
        client, account_id, isin="IE00EDIT006", current_value=1000, quantity=10, total_cost=900
    )
    position_b = _create_manual_position(
        client, account_id, isin="IE00EDIT007", current_value=500, quantity=5, total_cost=450
    )
    instrument_a_id = position_a["instrument"]["id"]

    response = client.put(
        f"/api/v1/positions/{position_b['id']}", json={"instrument_id": instrument_a_id}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "position_conflict"


def test_update_position_emits_audit_event(client: TestClient) -> None:
    _, account_id = _setup_account(client)
    position = _create_manual_position(
        client, account_id, isin="IE00EDIT008", current_value=1000, quantity=10, total_cost=900
    )

    client.put(f"/api/v1/positions/{position['id']}", json={"notes": "corrected entry"})

    with Session(get_engine()) as session:
        events = session.exec(
            select(AuditEvent).where(AuditEvent.event_type == "position_updated")
        ).all()
    assert len(events) == 1
    details = json.loads(events[0].details_json)
    assert details["notes"] == "corrected entry"


def test_delete_position_removes_it_everywhere_and_emits_audit_event(
    client: TestClient,
) -> None:
    _, account_id = _setup_account(client)
    position = _create_manual_position(
        client, account_id, isin="IE00DELETE01", current_value=1000, quantity=10, total_cost=900
    )

    response = client.delete(f"/api/v1/positions/{position['id']}")
    assert response.status_code == 204

    with Session(get_engine()) as session:
        assert session.get(Position, position["id"]) is None
        events = session.exec(
            select(AuditEvent).where(AuditEvent.event_type == "position_deleted")
        ).all()
    assert len(events) == 1
    details = json.loads(events[0].details_json)
    assert details["position_id"] == position["id"]

    listing = client.get("/api/v1/positions", params={"account_id": account_id}).json()
    assert listing["total"] == 0
    assert client.get(f"/api/v1/positions/{position['id']}").status_code == 400


def test_delete_position_not_found_returns_domain_error(client: TestClient) -> None:
    response = client.delete("/api/v1/positions/999999")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "position_not_found"
