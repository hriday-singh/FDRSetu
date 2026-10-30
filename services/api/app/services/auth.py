"""Login, refresh-token rotation with reuse detection, logout."""

import uuid
from dataclasses import dataclass
from datetime import UTC, timedelta

from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import utcnow
from app.errors import AppError
from app.models import RefreshToken, User
from app.repositories import users as repo
from app.security import (
    create_access_token,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str
    user: User


def _invalid() -> AppError:
    return AppError("UNAUTHORIZED", "Invalid or expired session", 401)


def _issue(session: Session, user: User, family_id: str) -> Tokens:
    raw, token_hash = new_refresh_token()
    days = get_settings().refresh_token_days
    session.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id,
            token_hash=token_hash,
            expires_at=utcnow() + timedelta(days=days),
        )
    )
    access = create_access_token(user.id, user.role, user.institution_id)
    return Tokens(access, raw, user)


def login(session: Session, email: str, password: str) -> Tokens:
    user = repo.by_email(session, email)
    ok = verify_password(user.password_hash if user else None, password)
    if user is None or not ok or not user.is_active:
        raise AppError("INVALID_CREDENTIALS", "Email or password is wrong", 401)
    tokens = _issue(session, user, str(uuid.uuid4()))
    audit.write(session, actor_id=user.id, action="auth.login", entity="user", entity_id=user.id)
    session.commit()
    return tokens


def refresh(session: Session, raw: str | None) -> Tokens:
    if not raw:
        raise _invalid()
    token = repo.refresh_by_hash(session, hash_refresh_token(raw))
    if token is None:
        raise _invalid()
    now = utcnow()
    if token.revoked_at is not None:
        # An already-rotated token came back: assume it was stolen, kill the whole family.
        repo.revoke_family(session, token.family_id, now)
        audit.write(
            session,
            actor_id=token.user_id,
            action="auth.refresh_reuse",
            entity="user",
            entity_id=token.user_id,
            new={"family_id": token.family_id},
        )
        session.commit()
        raise _invalid()
    user = session.get(User, token.user_id)
    if token.expires_at.replace(tzinfo=UTC) <= now or user is None or not user.is_active:
        raise _invalid()
    token.revoked_at = now
    tokens = _issue(session, user, token.family_id)
    session.commit()
    return tokens


def logout(session: Session, raw: str | None) -> None:
    token = repo.refresh_by_hash(session, hash_refresh_token(raw)) if raw else None
    if token is None:
        return
    repo.revoke_family(session, token.family_id, utcnow())
    audit.write(
        session,
        actor_id=token.user_id,
        action="auth.logout",
        entity="user",
        entity_id=token.user_id,
    )
    session.commit()
