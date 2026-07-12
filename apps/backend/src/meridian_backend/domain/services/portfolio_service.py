"""Portfolio and account CRUD. Cascade deletes are done explicitly here (not via DB
`ON DELETE CASCADE`) since SQLite only enforces that with `PRAGMA foreign_keys=ON`, which
isn't set on this engine — doing it in the service layer keeps behavior DB-agnostic ahead
of a possible future Postgres backend (CLAUDE.md §4).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    Account,
    AuditEvent,
    CashBalance,
    Portfolio,
    Position,
    Transaction,
)
from meridian_backend.domain.repository import get_or_create_user
from meridian_backend.domain.schemas.pagination import Page
from meridian_backend.domain.schemas.portfolio import (
    AccountCreate,
    AccountRead,
    AccountUpdate,
    PortfolioCreate,
    PortfolioRead,
    PortfolioUpdate,
)
from meridian_backend.errors import DomainError


def to_portfolio_read(portfolio: Portfolio) -> PortfolioRead:
    return PortfolioRead.model_validate(portfolio, from_attributes=True)


def to_account_read(account: Account) -> AccountRead:
    return AccountRead.model_validate(account, from_attributes=True)


def create_portfolio(
    session: Session, payload: PortfolioCreate, *, is_demo: bool = False
) -> Portfolio:
    user = get_or_create_user(session)
    portfolio = Portfolio(user_id=user.id, is_demo=is_demo, **payload.model_dump())
    session.add(portfolio)
    session.add(
        AuditEvent(
            event_type="portfolio_created",
            details_json=json.dumps({"name": portfolio.name}, default=str),
        )
    )
    session.commit()
    session.refresh(portfolio)
    return portfolio


def list_portfolios(session: Session, page: int, page_size: int) -> Page[PortfolioRead]:
    user = get_or_create_user(session)
    base = (
        select(Portfolio).where(Portfolio.user_id == user.id).order_by(Portfolio.created_at)  # type: ignore[arg-type]
    )
    total = len(session.exec(base).all())
    rows = session.exec(base.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(
        items=[to_portfolio_read(row) for row in rows], total=total, page=page, page_size=page_size
    )


def get_portfolio(session: Session, portfolio_id: int) -> Portfolio:
    user = get_or_create_user(session)
    portfolio = session.exec(
        select(Portfolio).where(Portfolio.id == portfolio_id, Portfolio.user_id == user.id)
    ).first()
    if portfolio is None:
        raise DomainError("portfolio_not_found", f"Portfolio {portfolio_id} not found.")
    return portfolio


def update_portfolio(session: Session, portfolio_id: int, payload: PortfolioUpdate) -> Portfolio:
    portfolio = get_portfolio(session, portfolio_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(portfolio, field, value)
    portfolio.updated_at = datetime.now(UTC)
    session.add(portfolio)
    session.add(
        AuditEvent(event_type="portfolio_updated", details_json=json.dumps(changes, default=str))
    )
    session.commit()
    session.refresh(portfolio)
    return portfolio


def delete_portfolio(session: Session, portfolio_id: int, *, force: bool = False) -> None:
    """`force=True` bypasses the demo-portfolio guard — only `demo_service.reset_demo_data`
    (an internal reset, not the public delete API) should ever pass it.
    """
    portfolio = get_portfolio(session, portfolio_id)
    if portfolio.is_demo and not force:
        raise DomainError(
            "cannot_delete_demo_portfolio",
            "The demo portfolio cannot be deleted. Use scripts/reset_demo.sh to reset it instead.",
        )

    accounts = session.exec(select(Account).where(Account.portfolio_id == portfolio_id)).all()
    for account in accounts:
        delete_account_data(session, account.id)  # type: ignore[arg-type]
        session.delete(account)

    session.delete(portfolio)
    session.add(
        AuditEvent(
            event_type="portfolio_deleted", details_json=json.dumps({"portfolio_id": portfolio_id})
        )
    )
    session.commit()


def create_account(session: Session, portfolio_id: int, payload: AccountCreate) -> Account:
    get_portfolio(session, portfolio_id)  # ownership check
    account = Account(portfolio_id=portfolio_id, **payload.model_dump())
    session.add(account)
    session.add(
        AuditEvent(
            event_type="account_created",
            details_json=json.dumps(
                {"portfolio_id": portfolio_id, "name": account.name}, default=str
            ),
        )
    )
    session.commit()
    session.refresh(account)
    return account


def list_accounts(session: Session, portfolio_id: int) -> list[Account]:
    get_portfolio(session, portfolio_id)
    return list(
        session.exec(
            select(Account).where(Account.portfolio_id == portfolio_id).order_by(Account.created_at)  # type: ignore[arg-type]
        ).all()
    )


def get_account(session: Session, account_id: int) -> Account:
    account = session.get(Account, account_id)
    if account is None:
        raise DomainError("account_not_found", f"Account {account_id} not found.")
    get_portfolio(session, account.portfolio_id)  # ownership check (raises if not owned)
    return account


def update_account(session: Session, account_id: int, payload: AccountUpdate) -> Account:
    account = get_account(session, account_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(account, field, value)
    account.updated_at = datetime.now(UTC)
    session.add(account)
    session.add(
        AuditEvent(event_type="account_updated", details_json=json.dumps(changes, default=str))
    )
    session.commit()
    session.refresh(account)
    return account


def delete_account_data(session: Session, account_id: int) -> None:
    for position in session.exec(select(Position).where(Position.account_id == account_id)).all():
        session.delete(position)
    for txn in session.exec(select(Transaction).where(Transaction.account_id == account_id)).all():
        session.delete(txn)
    for cash in session.exec(select(CashBalance).where(CashBalance.account_id == account_id)).all():
        session.delete(cash)


def delete_account(session: Session, account_id: int) -> None:
    account = get_account(session, account_id)
    delete_account_data(session, account_id)
    session.delete(account)
    session.add(
        AuditEvent(
            event_type="account_deleted", details_json=json.dumps({"account_id": account_id})
        )
    )
    session.commit()
