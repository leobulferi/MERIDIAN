"""Portfolio/account CRUD, cascade delete, demo-portfolio delete guard, audit events."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models import Account, AuditEvent, Position


def test_portfolio_crud(client: TestClient) -> None:
    created = client.post("/api/v1/portfolios", json={"name": "My Portfolio"})
    assert created.status_code == 201
    portfolio_id = created.json()["id"]
    assert created.json()["base_currency"] == "EUR"
    assert created.json()["is_demo"] is False

    listed = client.get("/api/v1/portfolios")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    fetched = client.get(f"/api/v1/portfolios/{portfolio_id}")
    assert fetched.status_code == 200

    renamed = client.put(f"/api/v1/portfolios/{portfolio_id}", json={"name": "Renamed"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Renamed"

    deleted = client.delete(f"/api/v1/portfolios/{portfolio_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/portfolios/{portfolio_id}").status_code == 400


def test_portfolio_not_found_returns_domain_error(client: TestClient) -> None:
    response = client.get("/api/v1/portfolios/999")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "portfolio_not_found"


def test_portfolio_create_rejects_empty_name(client: TestClient) -> None:
    response = client.post("/api/v1/portfolios", json={"name": "   "})
    assert response.status_code == 422


def test_account_crud_and_cascade_delete(client: TestClient) -> None:
    portfolio_id = client.post("/api/v1/portfolios", json={"name": "P"}).json()["id"]
    account = client.post(
        f"/api/v1/portfolios/{portfolio_id}/accounts",
        json={"name": "A", "broker": "Scalable Capital"},
    ).json()
    account_id = account["id"]
    assert account["broker"] == "Scalable Capital"

    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Test",
            "asset_class": "equity",
            "current_value": 10,
            "quantity": 1,
            "total_cost": 10,
            "currency": "EUR",
        },
    )

    with Session(get_engine()) as session:
        assert (
            len(session.exec(select(Position).where(Position.account_id == account_id)).all()) == 1
        )

    deleted = client.delete(f"/api/v1/accounts/{account_id}")
    assert deleted.status_code == 204

    with Session(get_engine()) as session:
        assert session.exec(select(Account).where(Account.id == account_id)).first() is None
        assert (
            len(session.exec(select(Position).where(Position.account_id == account_id)).all()) == 0
        )


def test_demo_portfolio_cannot_be_deleted_via_api(client: TestClient) -> None:
    reset = client.post("/api/v1/demo/reset")
    assert reset.status_code == 200
    demo_id = reset.json()["id"]

    response = client.delete(f"/api/v1/portfolios/{demo_id}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "cannot_delete_demo_portfolio"


def test_portfolio_creation_writes_audit_event(client: TestClient) -> None:
    client.post("/api/v1/portfolios", json={"name": "Audit Me"})

    with Session(get_engine()) as session:
        events = session.exec(
            select(AuditEvent).where(AuditEvent.event_type == "portfolio_created")
        ).all()
    assert len(events) == 1
    assert json.loads(events[0].details_json)["name"] == "Audit Me"
