from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import PortfolioRead
from meridian_backend.domain.services import portfolio_service
from meridian_backend.domain.services.demo_service import reset_demo_data

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/reset", response_model=PortfolioRead)
def reset_demo_route(session: Session = Depends(get_session)) -> PortfolioRead:
    portfolio = reset_demo_data(session)
    return portfolio_service.to_portfolio_read(portfolio)
