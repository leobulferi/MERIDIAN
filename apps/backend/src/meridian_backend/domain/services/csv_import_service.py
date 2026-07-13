"""CSV import: upload -> preview (headers + suggested mapping) -> validate/import (accept
or reject each row with a reason). Safe upload handling per CLAUDE.md §6:

- size limit (2 MB) and `.csv` extension enforced before parsing
- the client-supplied filename is *never* used to build a filesystem path — we only read
  its extension for validation, then parse the uploaded bytes via `tempfile` (which
  generates its own random name in a safe temp dir), so path traversal via filename is
  structurally impossible, not just filtered
- each row is validated independently; a bad row is rejected with a reason, never aborts
  the whole batch and never silently guesses a value it doesn't have

Broker-specific adapters (e.g. a future verified Scalable Capital export format) can be
added later by producing the same `dict[str, str]` row shape this module consumes, so this
generic mapping-based importer stays the common path.
"""

from __future__ import annotations

import csv
import io
import tempfile
from datetime import date, datetime
from pathlib import Path

from sqlmodel import Session

from meridian_backend.domain.models import AssetClass, TransactionType
from meridian_backend.domain.schemas.csv_import import (
    CSV_TARGET_FIELDS,
    CsvImportReport,
    CsvPreviewResponse,
    CsvRowResult,
)
from meridian_backend.domain.schemas.transaction import TransactionCreate
from meridian_backend.domain.services.instrument_service import find_or_create_instrument
from meridian_backend.domain.services.portfolio_service import get_account
from meridian_backend.domain.services.transaction_service import record_transaction
from meridian_backend.errors import DomainError

MAX_CSV_SIZE_BYTES = 2 * 1024 * 1024
ALLOWED_CSV_EXTENSIONS = frozenset({".csv"})
SAMPLE_ROW_COUNT = 5

_HEADER_SYNONYMS: dict[str, tuple[str, ...]] = {
    "type": ("type", "transaction_type", "tx_type"),
    "instrument_name": ("instrument_name", "name", "security", "description"),
    "ticker": ("ticker", "symbol"),
    "isin": ("isin",),
    "asset_class": ("asset_class", "assetclass", "asset_type"),
    "quantity": ("quantity", "qty", "shares", "units"),
    "price": ("price", "unit_price", "price_per_unit"),
    "fees": ("fees", "fee", "commission"),
    "currency": ("currency", "ccy"),
    "amount": ("amount", "total", "net_amount", "cash_amount"),
    "transacted_at": ("transacted_at", "date", "trade_date", "transaction_date"),
    "broker": ("broker",),
    "notes": ("notes", "note", "comment"),
}

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y")


def generate_template_csv() -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(CSV_TARGET_FIELDS))
    writer.writeheader()
    writer.writerow(
        {
            "type": "buy",
            "instrument_name": "iShares Core MSCI World UCITS ETF",
            "ticker": "",
            "isin": "IE00B4L5Y983",
            "asset_class": "etf",
            "quantity": "10",
            "price": "95.20",
            "fees": "1.00",
            "currency": "EUR",
            "amount": "",
            "transacted_at": "2026-01-15",
            "broker": "Scalable Capital",
            "notes": "",
        }
    )
    writer.writerow(
        {
            "type": "deposit",
            "instrument_name": "",
            "ticker": "",
            "isin": "",
            "asset_class": "",
            "quantity": "",
            "price": "",
            "fees": "",
            "currency": "EUR",
            "amount": "1000",
            "transacted_at": "2026-01-01",
            "broker": "",
            "notes": "Initial deposit",
        }
    )
    return buffer.getvalue()


def _validate_upload(filename: str, data: bytes) -> None:
    if len(data) > MAX_CSV_SIZE_BYTES:
        raise DomainError(
            "file_too_large",
            f"CSV file exceeds the {MAX_CSV_SIZE_BYTES // (1024 * 1024)} MB limit.",
        )
    # Path() here only extracts the extension for validation — it is never joined onto a
    # filesystem path, so a filename like "../../etc/passwd.csv" cannot escape anywhere.
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_CSV_EXTENSIONS:
        raise DomainError("invalid_file_type", "Only .csv files are accepted.")
    if not data.strip():
        raise DomainError("empty_file", "The uploaded file is empty.")


def _decode_csv(data: bytes) -> str:
    # Parse from a fresh temp file (its own randomly-named path, not derived from the
    # client's filename) rather than trusting in-memory bytes are already "safe" —
    # matches CLAUDE.md §6's "parse in a safe temp location". Read back via the same
    # open handle (seek+read) rather than reopening by path: on Windows, a second
    # `open()` of a still-open `NamedTemporaryFile` raises `PermissionError` (exclusive
    # lock), whereas POSIX allows it — seeking on the existing handle works on both.
    with tempfile.NamedTemporaryFile(suffix=".csv") as tmp:
        tmp.write(data)
        tmp.flush()
        tmp.seek(0)
        return tmp.read().decode("utf-8-sig", errors="replace")


def _suggest_mapping(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    normalized = {h: h.strip().lower().replace(" ", "_") for h in headers}
    for target_field, synonyms in _HEADER_SYNONYMS.items():
        for header, norm in normalized.items():
            if norm in synonyms:
                mapping[header] = target_field
                break
    return mapping


def preview_csv(filename: str, data: bytes) -> CsvPreviewResponse:
    _validate_upload(filename, data)
    text = _decode_csv(data)
    reader = csv.DictReader(io.StringIO(text))
    headers = list(reader.fieldnames or [])
    rows = list(reader)
    return CsvPreviewResponse(
        headers=headers,
        sample_rows=[{k: (v or "") for k, v in row.items()} for row in rows[:SAMPLE_ROW_COUNT]],
        suggested_mapping=_suggest_mapping(headers),
        row_count=len(rows),
    )


def _parse_date(raw: str) -> date:
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: '{raw}'.")


def _parse_float(raw: str) -> float | None:
    stripped = raw.strip()
    if not stripped:
        return None
    return float(stripped.replace(",", "."))


def _build_transaction_payload(
    session: Session, account_id: int, account_currency: str, mapped: dict[str, str]
) -> TransactionCreate:
    raw_type = mapped.get("type", "").strip().lower()
    if raw_type not in {t.value for t in TransactionType}:
        raise ValueError(f"Unknown transaction type '{raw_type}'.")
    txn_type = TransactionType(raw_type)

    currency = (mapped.get("currency") or account_currency).strip().upper() or account_currency
    transacted_at_raw = mapped.get("transacted_at", "").strip()
    if not transacted_at_raw:
        raise ValueError("Missing transacted_at date.")
    transacted_at = _parse_date(transacted_at_raw)

    instrument_id = None
    if txn_type in (TransactionType.BUY, TransactionType.SELL):
        name = mapped.get("instrument_name", "").strip()
        ticker = mapped.get("ticker", "").strip() or None
        isin = mapped.get("isin", "").strip() or None
        asset_class_raw = mapped.get("asset_class", "").strip().lower()
        if not name and not ticker and not isin:
            raise ValueError("BUY/SELL rows need instrument_name, ticker, or isin.")
        try:
            asset_class = AssetClass(asset_class_raw) if asset_class_raw else AssetClass.OTHER
        except ValueError as exc:
            raise ValueError(f"Unknown asset_class '{asset_class_raw}'.") from exc
        instrument = find_or_create_instrument(
            session,
            name=name or (ticker or isin or "Unnamed instrument"),
            asset_class=asset_class,
            currency=currency,
            ticker=ticker,
            isin=isin,
        )
        session.flush()
        instrument_id = instrument.id

    return TransactionCreate(
        account_id=account_id,
        instrument_id=instrument_id,
        type=txn_type,
        quantity=_parse_float(mapped.get("quantity", "")),
        price=_parse_float(mapped.get("price", "")),
        fees=_parse_float(mapped.get("fees", "")) or 0.0,
        currency=currency,
        amount=_parse_float(mapped.get("amount", "")),
        transacted_at=transacted_at,
        broker=mapped.get("broker", "").strip() or None,
        notes=mapped.get("notes", "").strip() or None,
    )


def import_csv(
    session: Session,
    account_id: int,
    filename: str,
    data: bytes,
    mapping: dict[str, str],
    *,
    dry_run: bool,
) -> CsvImportReport:
    account = get_account(session, account_id)
    _validate_upload(filename, data)
    text = _decode_csv(data)
    reader = csv.DictReader(io.StringIO(text))
    raw_rows = list(reader)

    results: list[CsvRowResult] = []
    accepted = 0
    for index, raw_row in enumerate(raw_rows, start=1):
        safe_raw_row = {k: (v or "") for k, v in raw_row.items()}
        mapped = {
            target_field: safe_raw_row.get(source_header, "")
            for source_header, target_field in mapping.items()
        }
        try:
            payload = _build_transaction_payload(session, account_id, account.currency, mapped)
            record_transaction(session, payload, commit=False)
        except (ValueError, DomainError) as exc:
            reason_code = exc.code if isinstance(exc, DomainError) else "invalid_row"
            results.append(
                CsvRowResult(
                    row_number=index,
                    accepted=False,
                    reason_code=reason_code,
                    reason_message=str(exc.message if isinstance(exc, DomainError) else exc),
                    raw_row=safe_raw_row,
                )
            )
            continue

        accepted += 1
        results.append(CsvRowResult(row_number=index, accepted=True, raw_row=safe_raw_row))

    if dry_run:
        session.rollback()
    else:
        session.commit()

    return CsvImportReport(
        dry_run=dry_run,
        total_rows=len(raw_rows),
        accepted_count=accepted,
        rejected_count=len(raw_rows) - accepted,
        rows=results,
    )
