"""Instruments are global reference data, deduplicated by identifier (ticker/ISIN) when
available, else by (name, asset_class). Used both by the manual position/transaction
entry routes and by CSV import, so lookup/creation lives in one place.
"""

from __future__ import annotations

from sqlmodel import Session, select

from meridian_backend.domain.models import (
    ASSET_CLASS_CAPABILITY,
    AssetClass,
    IdentifierType,
    Instrument,
    InstrumentIdentifier,
)
from meridian_backend.domain.schemas.instrument import InstrumentIdentifierRead, InstrumentRead
from meridian_backend.errors import DomainError


def to_instrument_read(session: Session, instrument: Instrument) -> InstrumentRead:
    identifiers = session.exec(
        select(InstrumentIdentifier).where(InstrumentIdentifier.instrument_id == instrument.id)
    ).all()
    return InstrumentRead(
        id=instrument.id,  # type: ignore[arg-type]
        name=instrument.name,
        asset_class=instrument.asset_class,
        capability_status=instrument.capability_status,
        currency=instrument.currency,
        exchange=instrument.exchange,
        identifiers=[
            InstrumentIdentifierRead(id_type=i.id_type, value=i.value) for i in identifiers
        ],
        created_at=instrument.created_at,
    )


def find_by_identifier(session: Session, id_type: IdentifierType, value: str) -> Instrument | None:
    identifier = session.exec(
        select(InstrumentIdentifier).where(
            InstrumentIdentifier.id_type == id_type, InstrumentIdentifier.value == value
        )
    ).first()
    if identifier is None:
        return None
    return session.get(Instrument, identifier.instrument_id)


def find_or_create_instrument(
    session: Session,
    *,
    name: str,
    asset_class: AssetClass,
    currency: str = "EUR",
    exchange: str | None = None,
    ticker: str | None = None,
    isin: str | None = None,
) -> Instrument:
    if isin:
        existing = find_by_identifier(session, IdentifierType.ISIN, isin)
        if existing is not None:
            return existing
    if ticker:
        existing = find_by_identifier(session, IdentifierType.TICKER, ticker)
        if existing is not None:
            return existing

    if not ticker and not isin:
        existing_by_name = session.exec(
            select(Instrument).where(Instrument.name == name, Instrument.asset_class == asset_class)
        ).first()
        if existing_by_name is not None:
            return existing_by_name

    instrument = Instrument(
        name=name,
        asset_class=asset_class,
        capability_status=ASSET_CLASS_CAPABILITY[asset_class],
        currency=currency,
        exchange=exchange,
    )
    session.add(instrument)
    session.flush()  # assign instrument.id without committing yet (caller controls commit)

    if ticker:
        session.add(
            InstrumentIdentifier(
                instrument_id=instrument.id, id_type=IdentifierType.TICKER, value=ticker
            )
        )
    if isin:
        session.add(
            InstrumentIdentifier(
                instrument_id=instrument.id, id_type=IdentifierType.ISIN, value=isin
            )
        )
    return instrument


def get_instrument(session: Session, instrument_id: int) -> Instrument:
    instrument = session.get(Instrument, instrument_id)
    if instrument is None:
        raise DomainError("instrument_not_found", f"Instrument {instrument_id} not found.")
    return instrument


def get_ticker_symbol(session: Session, instrument_id: int) -> str | None:
    """Market-data lookups need a ticker (e.g. "AAPL"), not our internal instrument id —
    an instrument entered manually or via CSV without one simply has no lookup key, which
    valuation must report honestly rather than guessing.
    """
    identifier = session.exec(
        select(InstrumentIdentifier).where(
            InstrumentIdentifier.instrument_id == instrument_id,
            InstrumentIdentifier.id_type == IdentifierType.TICKER,
        )
    ).first()
    return identifier.value if identifier else None


def search_instruments(
    session: Session, query: str | None, page: int, page_size: int
) -> tuple[list[Instrument], int]:
    stmt = select(Instrument)
    if query:
        like = f"%{query.lower()}%"
        stmt = stmt.where(Instrument.name.ilike(like))  # type: ignore[attr-defined]
    stmt = stmt.order_by(Instrument.name)
    total = len(session.exec(stmt).all())
    rows = session.exec(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return list(rows), total
