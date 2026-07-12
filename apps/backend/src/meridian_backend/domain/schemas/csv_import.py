from __future__ import annotations

from pydantic import BaseModel

# Target fields the column-mapping wizard maps uploaded CSV headers onto. Kept as a plain
# tuple (not an enum) since it's UI-facing configuration, not a domain invariant.
CSV_TARGET_FIELDS: tuple[str, ...] = (
    "type",
    "instrument_name",
    "ticker",
    "isin",
    "asset_class",
    "quantity",
    "price",
    "fees",
    "currency",
    "amount",
    "transacted_at",
    "broker",
    "notes",
)


class CsvPreviewResponse(BaseModel):
    headers: list[str]
    sample_rows: list[dict[str, str]]
    suggested_mapping: dict[str, str]
    row_count: int


class CsvRowResult(BaseModel):
    row_number: int
    accepted: bool
    reason_code: str | None = None
    reason_message: str | None = None
    raw_row: dict[str, str]


class CsvImportReport(BaseModel):
    dry_run: bool
    total_rows: int
    accepted_count: int
    rejected_count: int
    rows: list[CsvRowResult]
