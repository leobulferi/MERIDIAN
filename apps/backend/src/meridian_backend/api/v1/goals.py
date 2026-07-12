from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas import GoalCreate, GoalRead, GoalUpdate
from meridian_backend.domain.services import profile_service

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalRead])
def list_goals_route(session: Session = Depends(get_session)) -> list[GoalRead]:
    return [
        GoalRead.model_validate(g, from_attributes=True)
        for g in profile_service.list_goals(session)
    ]


@router.post("", response_model=GoalRead, status_code=status.HTTP_201_CREATED)
def create_goal_route(payload: GoalCreate, session: Session = Depends(get_session)) -> GoalRead:
    goal = profile_service.create_goal(session, payload)
    return GoalRead.model_validate(goal, from_attributes=True)


@router.get("/{goal_id}", response_model=GoalRead)
def get_goal_route(goal_id: int, session: Session = Depends(get_session)) -> GoalRead:
    goal = profile_service.get_goal(session, goal_id)
    return GoalRead.model_validate(goal, from_attributes=True)


@router.put("/{goal_id}", response_model=GoalRead)
def update_goal_route(
    goal_id: int, payload: GoalUpdate, session: Session = Depends(get_session)
) -> GoalRead:
    goal = profile_service.update_goal(session, goal_id, payload)
    return GoalRead.model_validate(goal, from_attributes=True)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal_route(goal_id: int, session: Session = Depends(get_session)) -> None:
    profile_service.delete_goal(session, goal_id)
