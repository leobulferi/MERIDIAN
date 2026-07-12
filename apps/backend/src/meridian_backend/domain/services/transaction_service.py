"""The transaction ledger's core engine: applying a transaction updates `Position` (for
BUY/SELL, via weighted-average cost basis) and `CashBalance` atomically, enforcing the two
hard invariants CLAUDE.md Phase 2 calls out explicitly:

- a SELL can never take a position's quantity below zero ("oversell" rejected)
- a transaction can never take an account's cash balance below zero, unless the account
  has `allow_negative_cash=True`

Both are raised as `DomainError` (never silently clamped or ignored — CLAUDE.md §1/§6:
never fabricate, don't compute with a result you know is wrong).
"""

from __future__ import annotations

import json

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    Account,
    AuditEvent,
    CashBalance,
    Instrument,
    Position,
    Transaction,
    TransactionType,
    utcnow,
)
from meridian_backend.domain.schemas.transaction import TransactionCreate, TransactionRead
from meridian_backend.domain.services.portfolio_service import get_account, list_accounts
from meridian_backend.errors import DomainError

_INSTRUMENT_REQUIRED_TYPES = (TransactionType.BUY, TransactionType.SELL)
_AMOUNT_REQUIRED_TYPES = (
    TransactionType.DIVIDEND,
    TransactionType.FEE,
    TransactionType.DEPOSIT,
    TransactionType.WITHDRAWAL,
)


def to_transaction_read(session: Session, txn: Transaction) -> TransactionRead:
    instrument_name = None
    if txn.instrument_id is not None:
        instrument = session.get(Instrument, txn.instrument_id)
        instrument_name = instrument.name if instrument else None
    return TransactionRead(
        id=txn.id,  # type: ignore[arg-type]
        account_id=txn.account_id,
        instrument_id=txn.instrument_id,
        instrument_name=instrument_name,
        type=txn.type,
        quantity=txn.quantity,
        price=txn.price,
        fees=txn.fees,
        currency=txn.currency,
        amount=txn.amount,
        transacted_at=txn.transacted_at,
        broker=txn.broker,
        notes=txn.notes,
        created_at=txn.created_at,
    )


def _get_or_create_cash_balance(session: Session, account_id: int, currency: str) -> CashBalance:
    cash = session.exec(
        select(CashBalance).where(
            CashBalance.account_id == account_id, CashBalance.currency == currency
        )
    ).first()
    if cash is None:
        cash = CashBalance(account_id=account_id, currency=currency, balance=0.0)
    return cash


def _apply_buy(
    session: Session, account: Account, payload: TransactionCreate
) -> tuple[float, Position]:
    if payload.quantity is None or payload.quantity <= 0:
        raise DomainError("invalid_quantity", "Quantity must be positive for a BUY.")
    if payload.price is None or payload.price < 0:
        raise DomainError("invalid_price", "Price cannot be negative.")

    position = session.exec(
        select(Position).where(
            Position.account_id == account.id, Position.instrument_id == payload.instrument_id
        )
    ).first()
    gross_cost = payload.quantity * payload.price + payload.fees

    if position is None:
        position = Position(
            account_id=account.id,
            instrument_id=payload.instrument_id,
            quantity=payload.quantity,
            avg_cost=gross_cost / payload.quantity,
            currency=payload.currency,
            opened_at=payload.transacted_at,
        )
    else:
        total_cost = position.quantity * position.avg_cost + gross_cost
        new_quantity = position.quantity + payload.quantity
        position.avg_cost = total_cost / new_quantity
        position.quantity = new_quantity
        position.updated_at = utcnow()

    return -gross_cost, position


def _apply_sell(
    session: Session, account: Account, payload: TransactionCreate
) -> tuple[float, Position]:
    if payload.quantity is None or payload.quantity <= 0:
        raise DomainError("invalid_quantity", "Quantity must be positive for a SELL.")
    if payload.price is None or payload.price < 0:
        raise DomainError("invalid_price", "Price cannot be negative.")

    position = session.exec(
        select(Position).where(
            Position.account_id == account.id, Position.instrument_id == payload.instrument_id
        )
    ).first()
    if position is None or position.quantity < payload.quantity:
        held = position.quantity if position else 0.0
        raise DomainError(
            "oversell",
            f"Cannot sell {payload.quantity} units — only {held} held.",
            details={"held": held, "requested": payload.quantity},
        )

    # Weighted-average cost basis: avg_cost of the remaining shares is unchanged by a sale.
    # Realized P&L is not computed here — no market/realized-price history exists yet
    # (Phase 3 territory); this only tracks quantity and cash, never fabricates a P&L figure.
    position.quantity -= payload.quantity
    position.updated_at = utcnow()

    net_proceeds = payload.quantity * payload.price - payload.fees
    return net_proceeds, position


def record_transaction(
    session: Session, payload: TransactionCreate, *, commit: bool = True
) -> Transaction:
    account = get_account(session, payload.account_id)

    position: Position | None = None
    if payload.type in _INSTRUMENT_REQUIRED_TYPES:
        if payload.instrument_id is None:
            raise DomainError(
                "instrument_required", f"{payload.type.value} transactions require an instrument."
            )
        if payload.type == TransactionType.BUY:
            cash_delta, position = _apply_buy(session, account, payload)
        else:
            cash_delta, position = _apply_sell(session, account, payload)
    elif payload.type in _AMOUNT_REQUIRED_TYPES:
        if payload.amount is None or payload.amount <= 0:
            raise DomainError(
                "amount_required", f"{payload.type.value} transactions require a positive amount."
            )
        if payload.type in (TransactionType.FEE, TransactionType.WITHDRAWAL):
            cash_delta = -payload.amount
        else:
            cash_delta = payload.amount
    else:  # pragma: no cover — exhaustive over TransactionType
        raise DomainError("unsupported_transaction_type", f"Unsupported type '{payload.type}'.")

    cash = _get_or_create_cash_balance(session, account.id, payload.currency)  # type: ignore[arg-type]
    new_balance = cash.balance + cash_delta
    if new_balance < 0 and not account.allow_negative_cash:
        raise DomainError(
            "negative_cash",
            "This transaction would make the account's cash balance negative.",
            details={"current_balance": cash.balance, "attempted_delta": cash_delta},
        )
    cash.balance = new_balance
    cash.updated_at = utcnow()

    txn = Transaction(
        account_id=account.id,
        instrument_id=payload.instrument_id,
        type=payload.type,
        quantity=payload.quantity,
        price=payload.price,
        fees=payload.fees,
        currency=payload.currency,
        amount=cash_delta,
        transacted_at=payload.transacted_at,
        broker=payload.broker,
        notes=payload.notes,
    )

    session.add(cash)
    if position is not None:
        session.add(position)
    session.add(txn)
    session.add(
        AuditEvent(
            event_type="transaction_created",
            details_json=json.dumps(
                {"account_id": account.id, "type": payload.type.value, "amount": cash_delta},
                default=str,
            ),
        )
    )

    if commit:
        session.commit()
        session.refresh(txn)
    else:
        session.flush()

    return txn


def list_transactions(
    session: Session, account_id: int | None, portfolio_id: int | None, page: int, page_size: int
) -> tuple[list[Transaction], int]:
    stmt = select(Transaction)
    if account_id is not None:
        get_account(session, account_id)
        stmt = stmt.where(Transaction.account_id == account_id)
    elif portfolio_id is not None:
        account_ids = [a.id for a in list_accounts(session, portfolio_id)]
        stmt = stmt.where(Transaction.account_id.in_(account_ids))  # type: ignore[attr-defined]

    total = len(session.exec(stmt).all())
    stmt = stmt.order_by(
        Transaction.transacted_at.desc(),  # type: ignore[attr-defined]
        Transaction.id.desc(),  # type: ignore[union-attr]
    )
    rows = session.exec(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return list(rows), total


def get_transaction(session: Session, transaction_id: int) -> Transaction:
    txn = session.get(Transaction, transaction_id)
    if txn is None:
        raise DomainError("transaction_not_found", f"Transaction {transaction_id} not found.")
    get_account(session, txn.account_id)  # ownership check
    return txn
