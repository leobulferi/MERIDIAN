"""Manual position entry and listing. Cost-basis math (weighted-average merge when a
position for the same account+instrument already exists) mirrors `TransactionService`'s
BUY handling exactly, so the two entry paths (manual vs. transaction-driven) always agree.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import AssetClass, AuditEvent, Position
from meridian_backend.domain.schemas.position import PositionCreate, PositionRead, PositionUpdate
from meridian_backend.domain.services import valuation_service
from meridian_backend.domain.services.instrument_service import (
    find_or_create_instrument,
    get_instrument,
    to_instrument_read,
)
from meridian_backend.domain.services.portfolio_service import get_account, list_accounts
from meridian_backend.errors import DomainError


def to_position_read(session: Session, position: Position) -> PositionRead:
    instrument = get_instrument(session, position.instrument_id)
    return PositionRead(
        id=position.id,  # type: ignore[arg-type]
        account_id=position.account_id,
        instrument=to_instrument_read(session, instrument),
        quantity=position.quantity,
        avg_cost=position.avg_cost,
        currency=position.currency,
        opened_at=position.opened_at,
        notes=position.notes,
        created_at=position.created_at,
        updated_at=position.updated_at,
        valuation=valuation_service.value_position(session, position),
    )


def manual_upsert_position(session: Session, payload: PositionCreate) -> Position:
    account = get_account(session, payload.account_id)

    if payload.instrument_id is not None:
        instrument = get_instrument(session, payload.instrument_id)
    else:
        if not payload.instrument_name or not payload.asset_class:
            raise DomainError(
                "instrument_required",
                "Provide either instrument_id or instrument_name + asset_class.",
            )
        try:
            asset_class = AssetClass(payload.asset_class)
        except ValueError as exc:
            raise DomainError(
                "invalid_asset_class", f"Unknown asset class '{payload.asset_class}'."
            ) from exc
        instrument = find_or_create_instrument(
            session,
            name=payload.instrument_name,
            asset_class=asset_class,
            currency=payload.currency,
            ticker=payload.ticker,
            isin=payload.isin,
        )
        session.flush()

    existing = session.exec(
        select(Position).where(
            Position.account_id == account.id, Position.instrument_id == instrument.id
        )
    ).first()

    entry_cost_per_unit = payload.avg_price + (
        payload.fees / payload.quantity if payload.quantity else 0.0
    )

    if existing is None:
        position = Position(
            account_id=account.id,
            instrument_id=instrument.id,
            quantity=payload.quantity,
            avg_cost=entry_cost_per_unit,
            currency=payload.currency,
            opened_at=payload.purchase_date,
            notes=payload.notes,
        )
    else:
        total_cost = existing.quantity * existing.avg_cost + payload.quantity * entry_cost_per_unit
        new_quantity = existing.quantity + payload.quantity
        existing.avg_cost = total_cost / new_quantity
        existing.quantity = new_quantity
        existing.updated_at = datetime.now(UTC)
        if payload.notes:
            existing.notes = payload.notes
        position = existing

    session.add(position)
    session.add(
        AuditEvent(
            event_type="position_manual_entry",
            details_json=json.dumps(
                {
                    "account_id": account.id,
                    "instrument_id": instrument.id,
                    "quantity": payload.quantity,
                },
                default=str,
            ),
        )
    )
    session.commit()
    session.refresh(position)
    return position


def list_positions(
    session: Session, account_id: int | None, portfolio_id: int | None
) -> list[Position]:
    stmt = select(Position)
    if account_id is not None:
        get_account(session, account_id)
        stmt = stmt.where(Position.account_id == account_id)
    elif portfolio_id is not None:
        account_ids = [a.id for a in list_accounts(session, portfolio_id)]
        stmt = stmt.where(Position.account_id.in_(account_ids))  # type: ignore[attr-defined]
    return list(session.exec(stmt.order_by(Position.created_at)).all())  # type: ignore[arg-type]


def get_position(session: Session, position_id: int) -> Position:
    position = session.get(Position, position_id)
    if position is None:
        raise DomainError("position_not_found", f"Position {position_id} not found.")
    get_account(session, position.account_id)  # ownership check
    return position


def update_position(session: Session, position_id: int, payload: PositionUpdate) -> Position:
    position = get_position(session, position_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(position, field, value)
    position.updated_at = datetime.now(UTC)
    session.add(position)
    session.add(
        AuditEvent(event_type="position_updated", details_json=json.dumps(changes, default=str))
    )
    session.commit()
    session.refresh(position)
    return position


def delete_position(session: Session, position_id: int) -> None:
    position = get_position(session, position_id)
    session.delete(position)
    session.add(
        AuditEvent(
            event_type="position_deleted", details_json=json.dumps({"position_id": position_id})
        )
    )
    session.commit()
