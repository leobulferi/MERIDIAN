"""Decisions API: analyze/list/get/dismiss/snooze, unsupported-asset-class refusal,
DEMO watermarking, and persistence (CLAUDE.md Phase 4 §9-§11, §14).
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from meridian_backend.db.session import get_engine
from meridian_backend.domain.models.decision import Decision, DecisionEvidence

AAPL = "AAPL"


def _setup_account(client: TestClient) -> tuple[int, int]:
    portfolio = client.post(
        "/api/v1/portfolios", json={"name": "Decisions Portfolio", "base_currency": "USD"}
    ).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts", json={"name": "A", "currency": "USD"}
    ).json()
    return portfolio["id"], account["id"]


def _add_equity_position(client: TestClient, account_id: int, qty: float = 5) -> None:
    # AAPL has real demo price data, so quantity is auto-derived from current_value in
    # the new value-based flow (Phase 4.1) — reverse-engineer current_value from the
    # actual demo price so the resulting quantity is still exactly `qty`.
    quote = client.get(
        "/api/v1/market-data/quote", params={"symbol": AAPL, "currency": "USD"}
    ).json()
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Apple Inc.",
            "asset_class": "equity",
            "ticker": AAPL,
            "current_value": qty * quote["price"],
            "total_cost": 100,
            "currency": "USD",
        },
    )


def test_analyze_generates_a_decision_with_full_explanation(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id)

    response = client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")
    assert response.status_code == 200
    body = response.json()
    assert len(body["decisions"]) == 1
    decision = body["decisions"][0]
    assert decision["action"] in ("buy", "buy_gradually", "hold", "reduce", "sell", "avoid", "wait")
    assert decision["is_demo"] is True  # demo provider data
    assert decision["freshness"] == "demo"
    assert len(decision["supporting_evidence"]) > 0 or len(decision["contrary_evidence"]) > 0
    assert len(decision["invalidation_conditions"]) > 0
    assert len(decision["assumptions"]) > 0
    assert decision["confidence"]["overall"] <= 0.5  # DEMO data hard cap


def test_analyze_never_recommends_new_money_on_demo_data(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id, qty=1)

    body = client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze").json()
    for decision in body["decisions"]:
        assert decision["action"] not in ("buy", "buy_gradually")


def test_analyze_reports_unsupported_asset_class(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    client.post(
        "/api/v1/positions",
        json={
            "account_id": account_id,
            "instrument_name": "Some Collectible",
            "asset_class": "other",
            "ticker": "COLLECT1",
            "current_value": 500,
            "quantity": 1,
            "total_cost": 500,
            "currency": "USD",
        },
    )

    body = client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze").json()
    assert body["decisions"] == []
    assert len(body["unsupported"]) == 1
    assert "unsupported_asset_class" in body["unsupported"][0]["reason"]


def test_analyze_persists_decision_and_evidence_rows(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id)
    client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")

    with Session(get_engine()) as session:
        decisions = session.exec(
            select(Decision).where(Decision.portfolio_id == portfolio_id)
        ).all()
        assert len(decisions) == 1
        evidence = session.exec(
            select(DecisionEvidence).where(DecisionEvidence.decision_id == decisions[0].id)
        ).all()
        assert len(evidence) > 0
        assert decisions[0].inputs_snapshot_json != ""


def test_list_decisions_returns_latest_and_excludes_dismissed(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id)
    client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")

    listed = client.get(f"/api/v1/portfolios/{portfolio_id}/decisions").json()
    assert len(listed) == 1
    decision_id = listed[0]["id"]

    detail = client.get(f"/api/v1/decisions/{decision_id}").json()
    assert detail["id"] == decision_id

    dismissed = client.post(f"/api/v1/decisions/{decision_id}/dismiss").json()
    assert dismissed["dismissed"] is True

    listed_after = client.get(f"/api/v1/portfolios/{portfolio_id}/decisions").json()
    assert listed_after == []


def test_snooze_hides_decision_until_the_given_date(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id)
    client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")
    decision_id = client.get(f"/api/v1/portfolios/{portfolio_id}/decisions").json()[0]["id"]

    future = (date.today() + timedelta(days=7)).isoformat()
    snoozed = client.post(f"/api/v1/decisions/{decision_id}/snooze", json={"until": future}).json()
    assert snoozed["snoozed_until"] == future

    listed = client.get(f"/api/v1/portfolios/{portfolio_id}/decisions").json()
    assert listed == []


def test_re_analyzing_appends_a_new_decision_rather_than_mutating(client: TestClient) -> None:
    portfolio_id, account_id = _setup_account(client)
    _add_equity_position(client, account_id)
    client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")
    client.post(f"/api/v1/portfolios/{portfolio_id}/decisions/analyze")

    with Session(get_engine()) as session:
        decisions = session.exec(
            select(Decision).where(Decision.portfolio_id == portfolio_id)
        ).all()
        assert len(decisions) == 2  # append-only, like Transaction

    listed = client.get(f"/api/v1/portfolios/{portfolio_id}/decisions").json()
    assert len(listed) == 1  # only the latest is surfaced


def test_glossary_endpoint_returns_terms(client: TestClient) -> None:
    response = client.get("/api/v1/glossary")
    assert response.status_code == 200
    terms = response.json()
    assert len(terms) > 10
    ids = {t["term_id"] for t in terms}
    assert {"volatility", "sharpe_ratio", "var", "rsi", "drawdown"}.issubset(ids)
