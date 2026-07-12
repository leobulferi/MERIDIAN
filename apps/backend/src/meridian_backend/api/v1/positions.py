from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import Page, PositionCreate, PositionRead, PositionUpdate
from meridian_backend.domain.services import position_service

router = APIRouter(prefix="/positions", tags=["positions"])


@router.get("", response_model=Page[PositionRead])
def list_positions_route(
    account_id: int | None = Query(None),
    portfolio_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page[PositionRead]:
    rows = position_service.list_positions(session, account_id, portfolio_id)
    total = len(rows)
    start = (page - 1) * page_size
    page_rows = rows[start : start + page_size]
    return Page(
        items=[position_service.to_position_read(session, p) for p in page_rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=PositionRead, status_code=status.HTTP_201_CREATED)
def create_position_route(
    payload: PositionCreate, session: Session = Depends(get_session)
) -> PositionRead:
    position = position_service.manual_upsert_position(session, payload)
    return position_service.to_position_read(session, position)


@router.get("/{position_id}", response_model=PositionRead)
def get_position_route(position_id: int, session: Session = Depends(get_session)) -> PositionRead:
    position = position_service.get_position(session, position_id)
    return position_service.to_position_read(session, position)


@router.put("/{position_id}", response_model=PositionRead)
def update_position_route(
    position_id: int, payload: PositionUpdate, session: Session = Depends(get_session)
) -> PositionRead:
    position = position_service.update_position(session, position_id, payload)
    return position_service.to_position_read(session, position)


@router.delete("/{position_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_position_route(position_id: int, session: Session = Depends(get_session)) -> None:
    position_service.delete_position(session, position_id)
