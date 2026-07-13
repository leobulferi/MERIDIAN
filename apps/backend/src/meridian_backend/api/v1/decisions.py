from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas.decision import DecisionRead, GenerateDecisionsResponse
from meridian_backend.domain.services import decision_engine, portfolio_service

router = APIRouter(tags=["decisions"])


@router.post(
    "/portfolios/{portfolio_id}/decisions/analyze", response_model=GenerateDecisionsResponse
)
def analyze_portfolio_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> GenerateDecisionsResponse:
    portfolio = portfolio_service.get_portfolio(session, portfolio_id)
    return decision_engine.generate_decisions(session, portfolio)


@router.get("/portfolios/{portfolio_id}/decisions", response_model=list[DecisionRead])
def list_decisions_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> list[DecisionRead]:
    portfolio_service.get_portfolio(session, portfolio_id)
    return decision_engine.list_decisions(session, portfolio_id)


@router.get("/decisions/{decision_id}", response_model=DecisionRead)
def get_decision_route(decision_id: int, session: Session = Depends(get_session)) -> DecisionRead:
    return decision_engine.get_decision(session, decision_id)


@router.post("/decisions/{decision_id}/dismiss", response_model=DecisionRead)
def dismiss_decision_route(
    decision_id: int, session: Session = Depends(get_session)
) -> DecisionRead:
    return decision_engine.dismiss_decision(session, decision_id)


class SnoozeRequest(BaseModel):
    until: str


@router.post("/decisions/{decision_id}/snooze", response_model=DecisionRead)
def snooze_decision_route(
    decision_id: int, payload: SnoozeRequest, session: Session = Depends(get_session)
) -> DecisionRead:
    return decision_engine.snooze_decision(session, decision_id, payload.until)
