"""CSV import: good file round-trip, malformed rows rejected with reasons, oversized/
wrong-MIME rejected, path-traversal-safe filename handling (CLAUDE.md §6).
"""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from httpx import Response

VALID_MAPPING = {
    "type": "type",
    "instrument_name": "instrument_name",
    "ticker": "ticker",
    "isin": "isin",
    "asset_class": "asset_class",
    "quantity": "quantity",
    "price": "price",
    "fees": "fees",
    "currency": "currency",
    "amount": "amount",
    "transacted_at": "transacted_at",
    "broker": "broker",
    "notes": "notes",
}

HEADER_ROW = ",".join(VALID_MAPPING.keys())


def _setup_account(client: TestClient) -> int:
    portfolio = client.post("/api/v1/portfolios", json={"name": "CSV Portfolio"}).json()
    account = client.post(
        f"/api/v1/portfolios/{portfolio['id']}/accounts", json={"name": "CSV Account"}
    ).json()
    return int(account["id"])


def _upload(
    client: TestClient,
    account_id: int,
    csv_text: str,
    *,
    dry_run: bool,
    filename: str = "import.csv",
) -> Response:
    response: Response = client.post(
        f"/api/v1/csv-import/{account_id}",
        params={"dry_run": str(dry_run).lower()},
        data={"mapping": json.dumps(VALID_MAPPING)},
        files={"file": (filename, csv_text.encode("utf-8"), "text/csv")},
    )
    return response


def test_download_template_contains_all_target_fields(client: TestClient) -> None:
    response = client.get("/api/v1/csv-import/template")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    for field in ("type", "instrument_name", "quantity", "price", "transacted_at"):
        assert field in response.text


def test_preview_suggests_mapping_from_headers(client: TestClient) -> None:
    csv_text = "Date,Type,Amount,Currency\n2026-01-01,deposit,100,EUR\n"
    response = client.post(
        "/api/v1/csv-import/preview",
        files={"file": ("upload.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["headers"] == ["Date", "Type", "Amount", "Currency"]
    assert body["suggested_mapping"]["Date"] == "transacted_at"
    assert body["suggested_mapping"]["Type"] == "type"
    assert body["suggested_mapping"]["Amount"] == "amount"
    assert body["row_count"] == 1


def test_good_csv_dry_run_does_not_persist_then_commit_does(client: TestClient) -> None:
    account_id = _setup_account(client)
    rows = [
        "deposit,,,,,,,,EUR,2000,2026-01-01,,Initial",
        "buy,Test ETF,,IE00TEST0001,etf,10,100,1,EUR,,2026-01-02,Scalable Capital,",
    ]
    csv_text = HEADER_ROW + "\n" + "\n".join(rows) + "\n"

    dry_run_response = _upload(client, account_id, csv_text, dry_run=True)
    assert dry_run_response.status_code == 200
    dry_body = dry_run_response.json()
    assert dry_body["dry_run"] is True
    assert dry_body["accepted_count"] == 2
    assert dry_body["rejected_count"] == 0

    # Nothing persisted after a dry run.
    positions_after_dry_run = client.get(
        "/api/v1/positions", params={"account_id": account_id}
    ).json()
    assert positions_after_dry_run["total"] == 0

    commit_response = _upload(client, account_id, csv_text, dry_run=False)
    assert commit_response.status_code == 200
    assert commit_response.json()["accepted_count"] == 2

    positions_after_commit = client.get(
        "/api/v1/positions", params={"account_id": account_id}
    ).json()
    assert positions_after_commit["total"] == 1
    assert positions_after_commit["items"][0]["quantity"] == 10


def test_malformed_rows_rejected_with_reasons_others_still_accepted(client: TestClient) -> None:
    account_id = _setup_account(client)
    rows = [
        "deposit,,,,,,,,EUR,1000,2026-01-01,,",  # valid
        "not_a_type,,,,,,,,EUR,10,2026-01-02,,",  # invalid type
        "deposit,,,,,,,,EUR,10,not-a-date,,",  # invalid date
        "sell,Nonexistent,,,equity,5,100,0,EUR,,2026-01-03,,",  # oversell (no position)
    ]
    csv_text = HEADER_ROW + "\n" + "\n".join(rows) + "\n"

    response = _upload(client, account_id, csv_text, dry_run=False)
    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] == 4
    assert body["accepted_count"] == 1
    assert body["rejected_count"] == 3

    rejected = [r for r in body["rows"] if not r["accepted"]]
    assert {r["row_number"] for r in rejected} == {2, 3, 4}
    for row in rejected:
        assert row["reason_code"]
        assert row["reason_message"]


def test_oversized_file_rejected(client: TestClient) -> None:
    account_id = _setup_account(client)
    huge_csv = HEADER_ROW + "\n" + ("deposit,,,,,,,,EUR,1,2026-01-01,,\n" * 200_000)
    assert len(huge_csv.encode("utf-8")) > 2 * 1024 * 1024

    response = _upload(client, account_id, huge_csv, dry_run=True)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "file_too_large"


def test_wrong_extension_rejected(client: TestClient) -> None:
    account_id = _setup_account(client)
    csv_text = HEADER_ROW + "\ndeposit,,,,,,,,EUR,1,2026-01-01,,\n"
    response = _upload(client, account_id, csv_text, dry_run=True, filename="not_a_csv.txt")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_file_type"


def test_path_traversal_filename_does_not_escape_or_error(client: TestClient) -> None:
    account_id = _setup_account(client)
    csv_text = HEADER_ROW + "\ndeposit,,,,,,,,EUR,1,2026-01-01,,\n"

    # A malicious filename must never be used to build a filesystem path — the server
    # generates its own temp path, so this should behave exactly like a normal upload.
    response = _upload(
        client, account_id, csv_text, dry_run=True, filename="../../../../etc/passwd.csv"
    )
    assert response.status_code == 200
    assert response.json()["accepted_count"] == 1
