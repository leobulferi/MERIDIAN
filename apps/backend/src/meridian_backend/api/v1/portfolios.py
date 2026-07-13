from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import (
    AccountCreate,
    AccountRead,
    AccountUpdate,
    DashboardResponse,
    Page,
    PortfolioAnalysis,
    PortfolioCreate,
    PortfolioRead,
    PortfolioUpdate,
)
from meridian_backend.domain.services import analysis_service, dashboard_service, portfolio_service

router = APIRouter(prefix="/portfolios", tags=["portfolios"])


@router.get("", response_model=Page[PortfolioRead])
def list_portfolios_route(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page[PortfolioRead]:
    return portfolio_service.list_portfolios(session, page, page_size)


@router.post("", response_model=PortfolioRead, status_code=status.HTTP_201_CREATED)
def create_portfolio_route(
    payload: PortfolioCreate, session: Session = Depends(get_session)
) -> PortfolioRead:
    portfolio = portfolio_service.create_portfolio(session, payload)
    return portfolio_service.to_portfolio_read(portfolio)


@router.get("/{portfolio_id}", response_model=PortfolioRead)
def get_portfolio_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> PortfolioRead:
    portfolio = portfolio_service.get_portfolio(session, portfolio_id)
    return portfolio_service.to_portfolio_read(portfolio)


@router.put("/{portfolio_id}", response_model=PortfolioRead)
def update_portfolio_route(
    portfolio_id: int, payload: PortfolioUpdate, session: Session = Depends(get_session)
) -> PortfolioRead:
    portfolio = portfolio_service.update_portfolio(session, portfolio_id, payload)
    return portfolio_service.to_portfolio_read(portfolio)


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio_route(portfolio_id: int, session: Session = Depends(get_session)) -> None:
    portfolio_service.delete_portfolio(session, portfolio_id)


@router.get("/{portfolio_id}/accounts", response_model=list[AccountRead])
def list_accounts_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> list[AccountRead]:
    accounts = portfolio_service.list_accounts(session, portfolio_id)
    return [portfolio_service.to_account_read(a) for a in accounts]


@router.post(
    "/{portfolio_id}/accounts", response_model=AccountRead, status_code=status.HTTP_201_CREATED
)
def create_account_route(
    portfolio_id: int, payload: AccountCreate, session: Session = Depends(get_session)
) -> AccountRead:
    account = portfolio_service.create_account(session, portfolio_id, payload)
    return portfolio_service.to_account_read(account)


@router.get("/{portfolio_id}/dashboard", response_model=DashboardResponse)
def get_dashboard_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> DashboardResponse:
    portfolio = portfolio_service.get_portfolio(session, portfolio_id)
    return dashboard_service.build_dashboard(session, portfolio)


@router.get("/{portfolio_id}/analysis", response_model=PortfolioAnalysis)
def get_portfolio_analysis_route(
    portfolio_id: int, session: Session = Depends(get_session)
) -> PortfolioAnalysis:
    portfolio = portfolio_service.get_portfolio(session, portfolio_id)
    return analysis_service.build_portfolio_analysis(session, portfolio)


account_router = APIRouter(prefix="/accounts", tags=["portfolios"])


@account_router.get("/{account_id}", response_model=AccountRead)
def get_account_route(account_id: int, session: Session = Depends(get_session)) -> AccountRead:
    account = portfolio_service.get_account(session, account_id)
    return portfolio_service.to_account_read(account)


@account_router.put("/{account_id}", response_model=AccountRead)
def update_account_route(
    account_id: int, payload: AccountUpdate, session: Session = Depends(get_session)
) -> AccountRead:
    account = portfolio_service.update_account(session, account_id, payload)
    return portfolio_service.to_account_read(account)


@account_router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account_route(account_id: int, session: Session = Depends(get_session)) -> None:
    portfolio_service.delete_account(session, account_id)
