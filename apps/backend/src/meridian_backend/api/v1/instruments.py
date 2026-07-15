from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.models import ASSET_CLASS_CAPABILITY
from meridian_backend.domain.schemas import InstrumentCreate, InstrumentRead, Page
from meridian_backend.domain.services import instrument_service

router = APIRouter(prefix="/instruments", tags=["instruments"])


@router.get("", response_model=Page[InstrumentRead])
def search_instruments_route(
    q: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page[InstrumentRead]:
    rows, total = instrument_service.search_instruments(session, q, page, page_size)
    return Page(
        items=[instrument_service.to_instrument_read(session, r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=InstrumentRead, status_code=status.HTTP_201_CREATED)
def create_instrument_route(
    payload: InstrumentCreate, session: Session = Depends(get_session)
) -> InstrumentRead:
    instrument = instrument_service.find_or_create_instrument(
        session,
        name=payload.name,
        asset_class=payload.asset_class,
        currency=payload.currency,
        exchange=payload.exchange,
        ticker=payload.ticker,
        isin=payload.isin,
    )
    instrument.capability_status = ASSET_CLASS_CAPABILITY[payload.asset_class]
    session.add(instrument)
    session.commit()
    session.refresh(instrument)
    return instrument_service.to_instrument_read(session, instrument)


@router.get("/{instrument_id}", response_model=InstrumentRead)
def get_instrument_route(
    instrument_id: int, session: Session = Depends(get_session)
) -> InstrumentRead:
    instrument = instrument_service.get_instrument(session, instrument_id)
    return instrument_service.to_instrument_read(session, instrument)
