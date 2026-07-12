"""Onboarding profile: validation, and the deterministic willingness/ability/required-risk
+ inconsistency rules, with hand-computed expectations.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_profile_defaults_and_partial_update(client: TestClient) -> None:
    initial = client.get("/api/v1/setup/profile")
    assert initial.status_code == 200
    assert initial.json()["completed"] is False
    assert initial.json()["summary"]["willingness"] is None

    updated = client.put(
        "/api/v1/setup/profile",
        json={"base_currency": "eur", "horizon_years": 10, "loss_tolerance": "medium"},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["base_currency"] == "EUR"
    assert body["horizon_years"] == 10
    assert body["summary"]["willingness"] == "medium"


def test_profile_rejects_unsupported_currency(client: TestClient) -> None:
    response = client.put("/api/v1/setup/profile", json={"base_currency": "XYZ"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_profile_rejects_negative_income(client: TestClient) -> None:
    response = client.put("/api/v1/setup/profile", json={"net_monthly_income": -100})
    assert response.status_code == 422


def test_willingness_maps_directly_from_loss_tolerance(client: TestClient) -> None:
    response = client.put("/api/v1/setup/profile", json={"loss_tolerance": "high"})
    assert response.json()["summary"]["willingness"] == "high"


def test_ability_downgraded_by_unstable_employment_and_no_emergency_fund(
    client: TestClient,
) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={
            "employment_stability": "unstable",
            "essential_monthly_expenses": 2000,
            "emergency_fund_amount": 0,
        },
    )
    # baseline MEDIUM(1) - unstable(-1) - inadequate emergency fund(-1) -> clamped to LOW
    assert response.json()["summary"]["ability"] == "low"


def test_ability_upgraded_by_stable_employment_and_strong_emergency_fund(
    client: TestClient,
) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={
            "employment_stability": "stable",
            "essential_monthly_expenses": 1000,
            "emergency_fund_amount": 8000,  # 8 months >= 6-month "strong" threshold
        },
    )
    # baseline MEDIUM(1) + stable(+1) + strong emergency fund(+1) -> clamped to HIGH
    assert response.json()["summary"]["ability"] == "high"


def test_inconsistency_no_emergency_fund_with_high_risk_tolerance(client: TestClient) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={"emergency_fund_amount": 0, "loss_tolerance": "high"},
    )
    codes = [i["code"] for i in response.json()["summary"]["inconsistencies"]]
    assert "no_emergency_fund_high_risk_tolerance" in codes


def test_inconsistency_high_interest_debt_before_investing(client: TestClient) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={
            "has_debts": True,
            "debts_avg_rate_pct": 12.0,
            "initial_capital": 5000,
        },
    )
    codes = [i["code"] for i in response.json()["summary"]["inconsistencies"]]
    assert "high_interest_debt_before_investing" in codes


def test_no_inconsistencies_for_clean_profile(client: TestClient) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={
            "emergency_fund_amount": 6000,
            "essential_monthly_expenses": 1000,
            "loss_tolerance": "low",
            "has_debts": False,
        },
    )
    assert response.json()["summary"]["inconsistencies"] == []


def test_proposed_liquidity_reserve_known_value(client: TestClient) -> None:
    response = client.put(
        "/api/v1/setup/profile",
        json={
            "employment_stability": "stable",
            "essential_monthly_expenses": 1000,
            "emergency_fund_amount": 1000,
        },
    )
    # stable -> 3 months target = 3000; existing 1000 -> reserve needed = 2000
    assert response.json()["summary"]["proposed_liquidity_reserve"] == 2000


def test_goal_crud_and_required_risk(client: TestClient) -> None:
    client.put(
        "/api/v1/setup/profile",
        json={"initial_capital": 1000, "monthly_contribution": 100, "horizon_years": 5},
    )
    created = client.post(
        "/api/v1/goals",
        json={"name": "House deposit", "target_amount": 100000, "target_date": "2031-01-01"},
    )
    assert created.status_code == 201
    goal_id = created.json()["id"]

    # total_contributions = 1000 + 100*12*5 = 7000; coverage = 7000/100000 = 0.07 -> HIGH
    profile = client.get("/api/v1/setup/profile").json()
    assert profile["summary"]["required"] == "high"

    listed = client.get("/api/v1/goals")
    assert len(listed.json()) == 1

    updated = client.put(f"/api/v1/goals/{goal_id}", json={"target_amount": 5000})
    assert updated.status_code == 200
    assert updated.json()["target_amount"] == 5000

    deleted = client.delete(f"/api/v1/goals/{goal_id}")
    assert deleted.status_code == 204
    assert client.get("/api/v1/goals").json() == []


def test_goal_rejects_non_positive_target(client: TestClient) -> None:
    response = client.post("/api/v1/goals", json={"name": "Bad goal", "target_amount": 0})
    assert response.status_code == 422
