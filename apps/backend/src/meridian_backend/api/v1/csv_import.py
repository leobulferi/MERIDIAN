from __future__ import annotations

import json

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import PlainTextResponse
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import CsvImportReport, CsvPreviewResponse
from meridian_backend.domain.services import csv_import_service

router = APIRouter(prefix="/csv-import", tags=["csv-import"])


@router.get("/template")
def download_template_route() -> PlainTextResponse:
    csv_text = csv_import_service.generate_template_csv()
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="meridian_import_template.csv"'},
    )


@router.post("/preview", response_model=CsvPreviewResponse)
async def preview_csv_route(file: UploadFile = File(...)) -> CsvPreviewResponse:
    data = await file.read()
    return csv_import_service.preview_csv(file.filename or "upload.csv", data)


@router.post("/{account_id}", response_model=CsvImportReport)
async def import_csv_route(
    account_id: int,
    mapping: str = Form(...),
    dry_run: bool = Query(True),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> CsvImportReport:
    data = await file.read()
    mapping_dict: dict[str, str] = json.loads(mapping)
    return csv_import_service.import_csv(
        session, account_id, file.filename or "upload.csv", data, mapping_dict, dry_run=dry_run
    )
