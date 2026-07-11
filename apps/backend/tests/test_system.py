from fastapi.testclient import TestClient


def test_health_reports_ok_on_a_freshly_migrated_db(client: TestClient) -> None:
    response = client.get("/api/v1/system/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True
    assert body["backend"]["status"] == "ok"
    assert body["database"]["status"] == "ok"
    assert body["database"]["up_to_date"] is True
    assert body["database"]["current_revision"] == body["database"]["migration_head"]
    assert body["app_version"]


def test_diagnostics_includes_environment_and_network_info(client: TestClient) -> None:
    response = client.get("/api/v1/system/diagnostics")

    assert response.status_code == 200
    body = response.json()
    assert body["environment"] == "development"
    assert body["low_resource_mode"] is True
    assert body["python_version"]
    assert body["network"]["backend"].startswith("http://")
    assert body["network"]["frontend"].startswith("http://")
    assert "iphone_access_hint" in body
