"""Demo portfolio seeding/reset: labeled DEMO, consistent cost basis, idempotent reset."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_demo_reset_seeds_labeled_demo_portfolio(client: TestClient) -> None:
    response = client.post("/api/v1/demo/reset")
    assert response.status_code == 200
    body = response.json()
    assert body["is_demo"] is True

    portfolios = client.get("/api/v1/portfolios").json()["items"]
    assert any(p["is_demo"] for p in portfolios)

    dashboard = client.get(f"/api/v1/portfolios/{body['id']}/dashboard").json()
    assert dashboard["is_demo"] is True
    assert dashboard["has_data"] is True


def test_demo_reset_is_idempotent_and_replaces_previous(client: TestClient) -> None:
    client.post("/api/v1/demo/reset")
    client.post("/api/v1/demo/reset")

    # A fresh demo portfolio replaces the old one each time — never duplicated. (SQLite
    # reuses row ids after a delete when the table has no AUTOINCREMENT keyword, so the
    # id itself isn't a reliable "it's a new row" signal — count is.)
    portfolios = client.get("/api/v1/portfolios").json()["items"]
    demo_portfolios = [p for p in portfolios if p["is_demo"]]
    assert len(demo_portfolios) == 1


def test_demo_seed_cost_basis_matches_seed_file(client: TestClient) -> None:
    portfolio = client.post("/api/v1/demo/reset").json()
    positions = client.get("/api/v1/positions", params={"portfolio_id": portfolio["id"]}).json()[
        "items"
    ]

    etf = next(
        p for p in positions if p["instrument"]["name"] == "iShares Core MSCI World UCITS ETF"
    )
    # 50 @ 90 + 1.5 fees = 4501.5; then 10 @ 96.5 + 1 fee = 966; total 5467.5 / 60 = 91.125
    assert etf["quantity"] == pytest.approx(60)
    assert etf["avg_cost"] == pytest.approx(91.125)


def test_demo_reset_cli_entrypoint_runs_without_detached_instance_error(migrated_db: str) -> None:
    """Regression test: `demo_reset.main()` used to access ORM attributes after its
    `Session` context manager had already closed, raising `DetachedInstanceError`. Only
    exercising the CLI module (not just the API route, which stays inside a request-scoped
    session) catches this class of bug.
    """
    from meridian_backend import demo_reset

    demo_reset.main()  # must not raise
