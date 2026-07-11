import json

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models import AuditEvent


def test_get_settings_returns_defaults_on_first_run(client: TestClient) -> None:
    response = client.get("/api/v1/setup/settings")

    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "it"
    assert body["base_currency"] == "EUR"
    assert body["theme"] == "dark"
    assert body["low_resource_mode"] is True
    assert body["demo_mode"] is True


def test_put_settings_applies_valid_changes(client: TestClient) -> None:
    response = client.put(
        "/api/v1/setup/settings",
        json={"language": "en", "base_currency": "usd", "demo_mode": False},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "en"
    assert body["base_currency"] == "USD"
    assert body["demo_mode"] is False
    # Untouched fields are preserved, not reset.
    assert body["low_resource_mode"] is True


def test_put_settings_rejects_unsupported_currency(client: TestClient) -> None:
    response = client.put("/api/v1/setup/settings", json={"base_currency": "XYZ"})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert "base_currency" in json.dumps(body["error"]["details"])


def test_put_settings_rejects_unsupported_language(client: TestClient) -> None:
    response = client.put("/api/v1/setup/settings", json={"language": "fr"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_put_settings_writes_an_audit_event(client: TestClient) -> None:
    client.put("/api/v1/setup/settings", json={"language": "en"})

    with Session(get_engine()) as session:
        events = session.exec(select(AuditEvent)).all()

    assert len(events) == 1
    assert events[0].event_type == "settings_updated"
    details = json.loads(events[0].details_json)
    assert details["after"]["language"] == "en"
