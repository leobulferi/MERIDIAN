"""Repository functions for the implicit single-user row and its settings.

Kept separate from HTTP routes per CLAUDE.md §4 ("domain models ≠ HTTP routes").
"""

from __future__ import annotations

from sqlmodel import Session, select

from meridian_backend.domain.models import User, UserSettings


def get_or_create_user(session: Session) -> User:
    user = session.exec(select(User)).first()
    if user is None:
        user = User()
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def get_or_create_user_settings(session: Session) -> UserSettings:
    user = get_or_create_user(session)

    settings_row = session.exec(select(UserSettings).where(UserSettings.user_id == user.id)).first()
    if settings_row is None:
        settings_row = UserSettings(user_id=user.id)
        session.add(settings_row)
        session.commit()
        session.refresh(settings_row)

    return settings_row
