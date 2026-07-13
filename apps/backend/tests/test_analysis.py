"""Portfolio analysis endpoint: real computation from demo price history, honest
NotComputable states, and the goal-distance projection (CLAUDE.md Phase 4 §6/§7).
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

AAPL = "AAPL"
MSFT = "MSFT"


def _setup_account(client: TestClient) -> tuple[int, int]:
    portfolio = client.post(
        "/api/v1/portfolios", json={"name": "Analysis Portfolio", "base_currency": "USD"}
    ).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts", json={"name": "A", "currency": "USD"}
    ).json()
    return portfolio["id"], account["id"]


def _add_position(client: TestClient, account_id: int, name: str, ticker: str, qty: float) -> None:
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": name,
            "asset_class": "equity",
            "ticker": ticker,
            "quantity": qty,
            "avg_price": 100,
            "currency": "USD",
        },
    )


def test_analysis_not_computable_with_no_positions(client: TestClient) -> None:
    portfolio_id, _ = _setup_account(client)
    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    assert analysis["concentration"]["not_computable_reason"] is not None
    assert analysis["risk"]["not_computable_reason"] is not None
    assert analysis["data_quality_label"] == "unknown"


def test_analysis_computes_concentration_and_allocation_for_single_position(
    client: TestClient,
) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_position(client, account_id, "Apple Inc.", AAPL, 10)

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    assert analysis["concentration"]["top_n_weight_pct"] == pytest.approx(100.0, abs=0.1)
    assert analysis["concentration"]["hhi"] == pytest.approx(1.0, abs=0.01)
    assert analysis["allocation_by_asset_class"][0]["label"] == "equity"
    assert analysis["positions"][0]["weight_pct"] == pytest.approx(100.0, abs=0.1)
    assert analysis["positions"][0]["volatility_pct"] is not None
    assert analysis["data_quality_label"] in ("good", "degraded", "poor")


def test_analysis_risk_metrics_computable_with_two_positions(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_position(client, account_id, "Apple Inc.", AAPL, 10)
    _add_position(client, account_id, "Microsoft Corporation", MSFT, 5)

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    risk = analysis["risk"]
    assert risk["not_computable_reason"] is None
    assert risk["positions_covered"] == 2
    assert risk["volatility_pct"] is not None
    assert risk["max_drawdown_pct"] is not None
    assert risk["max_drawdown_pct"] <= 0.0
    assert risk["historical_var_95_pct"] is not None
    assert risk["historical_var_95_pct"] <= 0.0


def test_analysis_position_without_ticker_reports_reason(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Unlisted Fund",
            "asset_class": "fund",
            "quantity": 1,
            "avg_price": 500,
            "currency": "USD",
        },
    )

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    assert analysis["positions"][0]["not_computable_reason"] is not None


def test_analysis_performance_since_inception_not_computable_without_cash_flows(
    client: TestClient,
) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_position(client, account_id, "Apple Inc.", AAPL, 10)

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    perf = analysis["performance_since_inception"]
    assert perf["method"] == "money_weighted_xirr"
    assert perf["not_computable_reason"] is not None


def test_analysis_performance_since_inception_computes_with_deposit_and_position(
    client: TestClient,
) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "type": "deposit",
            "amount": 1000,
            "currency": "USD",
            "transacted_at": (date.today() - timedelta(days=365)).isoformat(),
        },
    )
    _add_position(client, account_id, "Apple Inc.", AAPL, 5)

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    perf = analysis["performance_since_inception"]
    assert perf["annualized_return_pct"] is not None


def test_analysis_goal_distance_projection(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_position(client, account_id, "Apple Inc.", AAPL, 10)
    client.put(
        "/api/v1/setup/profile", json={"monthly_contribution": 200, "base_currency": "USD"}
    )
    future_date = (date.today() + timedelta(days=365 * 5)).isoformat()
    client.post(
        "/api/v1/goals",
        json={"name": "Retirement", "target_amount": 100000, "target_date": future_date},
    )

    analysis = client.get(f"/api/v1/portfolios/{portfolio_id}/analysis").json()
    assert len(analysis["goal_distance"]) == 1
    goal = analysis["goal_distance"][0]
    assert goal["projected_value"] is not None
    assert goal["status"] in ("on_track", "behind", "ahead")
    assert goal["assumed_annual_return_pct"] == pytest.approx(4.0)
