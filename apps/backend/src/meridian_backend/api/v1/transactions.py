from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import Page, TransactionCreate, TransactionRead
from meridian_backend.domain.services import transaction_service

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=Page[TransactionRead])
def list_transactions_route(
    account_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page[TransactionRead]:
    rows, total = transaction_service.list_transactions(
        session, account_id, portfolio_id, page, page_size
    )
    return Page(
        items=[transaction_service.to_transaction_read(session, t) for t in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction_route(
    payload: TransactionCreate, session: Session = Depends(get_session)
) -> TransactionRead:
    txn = transaction_service.record_transaction(session, payload)
    return transaction_service.to_transaction_read(session, txn)


@router.get("/{transaction_id}", response_model=TransactionRead)
def get_transaction_route(
    transaction_id: int, session: Session = Depends(get_session)
) -> TransactionRead:
    txn = transaction_service.get_transaction(session, transaction_id)
    return transaction_service.to_transaction_read(session, txn)
