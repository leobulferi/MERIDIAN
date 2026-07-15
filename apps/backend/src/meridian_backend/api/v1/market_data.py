from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas.market_data import (
    GainersResponseSchema,
    HistorySchema,
    InstrumentSearchResultSchema,
    QuoteSchema,
)
from meridian_backend.domain.services import market_data_service

router = APIRouter(prefix="/market-data", tags=["market-data"])


@router.get("/quote", response_model=QuoteSchema)
def get_quote_route(
    symbol: str = Query(...),
    currency: str = Query("USD"),
    session: Session = Depends(get_session),
) -> QuoteSchema:
    return market_data_service.get_quote(session, symbol.upper(), currency)


@router.get("/history", response_model=HistorySchema)
def get_history_route(
    symbol: str = Query(...),
    currency: str = Query("USD"),
    days: int = Query(90, ge=1, le=1500),
    session: Session = Depends(get_session),
) -> HistorySchema:
    return market_data_service.get_history(session, symbol.upper(), currency, days)


@router.get("/search", response_model=list[InstrumentSearchResultSchema])
def search_market_instruments_route(
    q: str = Query(..., min_length=1), session: Session = Depends(get_session)
) -> list[InstrumentSearchResultSchema]:
    return market_data_service.search_instruments(session, q)


@router.get("/gainers", response_model=GainersResponseSchema)
def get_top_gainers_route(session: Session = Depends(get_session)) -> GainersResponseSchema:
    return market_data_service.get_top_gainers(session)
