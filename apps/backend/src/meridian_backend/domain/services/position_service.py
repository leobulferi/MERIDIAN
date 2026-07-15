"""Manual position entry and listing. Cost-basis math (weighted-average merge when a
position for the same account+instrument already exists) mirrors `TransactionService`'s
BUY handling exactly, so the two entry paths (manual vs. transaction-driven) always agree.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlmodel import Session, select

from meridian_backend.domain.models import AssetClass, AuditEvent, Instrument, Position
from meridian_backend.domain.schemas.position import PositionCreate, PositionRead, PositionUpdate
from meridian_backend.domain.services import market_data_service, valuation_service
from meridian_backend.domain.services.instrument_service import (
    find_or_create_instrument,
    get_instrument,
    get_ticker_symbol,
    to_instrument_read,
)
from meridian_backend.domain.services.portfolio_service import get_account, list_accounts
from meridian_backend.errors import DomainError

# Fractional-share quantities are rounded to this many decimals to avoid float noise
# (e.g. 500 / 3 -> 166.666667, not an ever-lengthening float repr) while still keeping
# enough precision that the implied price (current_value / quantity) rounds back cleanly.
QUANTITY_PRECISION = 6


def _resolve_quantity_and_cost(
    session: Session,
    instrument: Instrument,
    currency: str,
    current_value: float,
    total_cost: float | None,
    quantity: float | None,
) -> tuple[float, float]:
    """Returns (quantity, cost_basis_per_unit).

    Value-based by default: if a live price is available, quantity is *always* derived
    from `current_value / latest_price` (an explicit `quantity` is ignored in this path —
    the whole point of value-based entry is not needing it). If no live price is available,
    `quantity` becomes required (raises `DomainError` prompting manual entry instead of
    guessing). `total_cost`, when given, is the *total* amount paid for the whole position
    (not a per-share price — Phase 4.2 bugfix, see `PositionCreate` docstring), so cost
    basis per unit is `total_cost / quantity`; when omitted, cost basis falls back to the
    entry-time unit price (computed or implied), so P&L starts flat and tracks from today
    onward — CLAUDE.md §1 "never fabricate": we never invent a historical cost.
    """
    ticker = get_ticker_symbol(session, instrument.id) if instrument.id is not None else None
    latest_price: float | None = None
    if ticker is not None:
        try:
            quote = market_data_service.get_quote(session, ticker, currency)
        except DomainError:
            latest_price = None
        else:
            latest_price = quote.price

    if latest_price is not None:
        resolved_quantity = round(current_value / latest_price, QUANTITY_PRECISION)
        cost_per_unit = total_cost / resolved_quantity if total_cost is not None else latest_price
        return resolved_quantity, cost_per_unit

    if quantity is None:
        raise DomainError(
            "no_live_price_manual_quantity_required",
            "No live price is available for this instrument right now (provider "
            "unavailable or daily quota exhausted), so the quantity can't be computed "
            "from the current value automatically. Enter the quantity manually to "
            "continue.",
        )
    cost_per_unit = total_cost / quantity if total_cost is not None else current_value / quantity
    return quantity, cost_per_unit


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
            exchange=payload.exchange,
            ticker=payload.ticker,
            isin=payload.isin,
        )
        session.flush()

    existing = session.exec(
        select(Position).where(
            Position.account_id == account.id, Position.instrument_id == instrument.id
        )
    ).first()

    quantity, entry_cost_per_unit = _resolve_quantity_and_cost(
        session,
        instrument,
        payload.currency,
        payload.current_value,
        payload.total_cost,
        payload.quantity,
    )

    if existing is None:
        position = Position(
            account_id=account.id,
            instrument_id=instrument.id,
            quantity=quantity,
            avg_cost=entry_cost_per_unit,
            currency=payload.currency,
            opened_at=payload.purchase_date,
            notes=payload.notes,
        )
    else:
        total_cost = existing.quantity * existing.avg_cost + quantity * entry_cost_per_unit
        new_quantity = existing.quantity + quantity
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
                    "current_value": payload.current_value,
                    "quantity": quantity,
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
    """Edits a position in place. `current_value` (optionally paired with `total_cost` or a
    manual `quantity` fallback) re-resolves quantity/cost basis exactly like
    `manual_upsert_position`'s creation path; a bare `total_cost` re-derives the cost basis
    for the position's current quantity; a bare `quantity` corrects the share count without
    touching the cost basis. Omitting all three leaves quantity/cost basis untouched.
    """
    position = get_position(session, position_id)
    changes = payload.model_dump(exclude_unset=True)

    target_account_id = (
        payload.account_id if payload.account_id is not None else position.account_id
    )
    target_instrument_id = (
        payload.instrument_id if payload.instrument_id is not None else position.instrument_id
    )
    if payload.account_id is not None:
        get_account(session, payload.account_id)
    if payload.instrument_id is not None:
        get_instrument(session, payload.instrument_id)

    if (target_account_id, target_instrument_id) != (position.account_id, position.instrument_id):
        conflict = session.exec(
            select(Position).where(
                Position.account_id == target_account_id,
                Position.instrument_id == target_instrument_id,
                Position.id != position.id,
            )
        ).first()
        if conflict is not None:
            raise DomainError(
                "position_conflict",
                "A position already exists for that account and instrument. Merge by "
                "re-entering the position instead, or delete the other one first.",
            )
        position.account_id = target_account_id
        position.instrument_id = target_instrument_id

    if payload.currency is not None:
        position.currency = payload.currency

    if payload.current_value is not None:
        instrument = get_instrument(session, target_instrument_id)
        quantity, cost_per_unit = _resolve_quantity_and_cost(
            session,
            instrument,
            position.currency,
            payload.current_value,
            payload.total_cost,
            payload.quantity,
        )
        position.quantity = quantity
        position.avg_cost = cost_per_unit
    elif payload.total_cost is not None:
        if payload.quantity is not None:
            position.quantity = payload.quantity
        position.avg_cost = payload.total_cost / position.quantity
    elif payload.quantity is not None:
        position.quantity = payload.quantity

    if "purchase_date" in changes:
        position.opened_at = payload.purchase_date
    if "notes" in changes:
        position.notes = payload.notes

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
