"""Rules status and the trusted bank key directory. Admin only (enforced in routers)."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import audit
from app.db import utcnow
from app.errors import AppError, not_found
from app.models import Institution, Rule, TrustedKey, User
from app.models.enums import Role
from app.rules.loader import RuleView, sync, to_view
from app.security import hash_password
from sealing import public_key_from_b64

# ---------- rules ----------


def list_rules(session: Session) -> list[RuleView]:
    sync(session)
    session.commit()
    return [to_view(r) for r in session.scalars(select(Rule).order_by(Rule.id))]


def get_rule(session: Session, rule_id: str) -> RuleView:
    sync(session)
    session.commit()
    row = session.get(Rule, rule_id)
    if row is None:
        raise not_found("Rule")
    return to_view(row)


def set_rule_status(
    session: Session, actor: User, rule_id: str, status: str, reason: str
) -> RuleView:
    sync(session)
    row = session.get(Rule, rule_id)
    if row is None:
        raise not_found("Rule")
    old = row.status
    row.status = status
    row.status_changed_by = actor.id
    row.status_changed_at = utcnow()
    audit.write(
        session,
        actor_id=actor.id,
        action="rule.status",
        entity="rule",
        entity_id=row.id,
        old={"status": old},
        new={"status": status},
        reason=reason,
        rule_version=f"{row.id}@{row.version}",
    )
    session.commit()
    return to_view(row)


# ---------- trusted keys ----------


def list_keys(session: Session) -> list[TrustedKey]:
    return list(session.scalars(select(TrustedKey).order_by(TrustedKey.id)))


def add_key(
    session: Session, actor: User, bank_id: str, key_id: str, public_key: str
) -> TrustedKey:
    try:
        public_key_from_b64(public_key)
    except ValueError as exc:
        raise AppError(
            "VALIDATION_ERROR", "public_key must be a base64 raw Ed25519 key", 422
        ) from exc
    row = TrustedKey(bank_id=bank_id, key_id=key_id, public_key=public_key, added_by=actor.id)
    session.add(row)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise AppError("CONFLICT", "key already registered for this bank", 409) from exc
    audit.write(
        session,
        actor_id=actor.id,
        action="trusted_key.add",
        entity="trusted_key",
        entity_id=row.id,
        new={"bank_id": bank_id, "key_id": key_id, "public_key": public_key},
    )
    session.commit()
    return row


def revoke_key(session: Session, actor: User, key_pk: int, reason: str) -> TrustedKey:
    row = session.get(TrustedKey, key_pk)
    if row is None:
        raise not_found("Trusted key")
    row.revoked_at = row.revoked_at or utcnow()
    audit.write(
        session,
        actor_id=actor.id,
        action="trusted_key.revoke",
        entity="trusted_key",
        entity_id=row.id,
        reason=reason,
    )
    session.commit()
    return row


# ---------- users ----------


def list_users(session: Session) -> list[User]:
    return list(session.scalars(select(User).order_by(User.id)))


def create_user(
    session: Session,
    actor: User,
    *,
    name: str,
    email: str,
    role: Role,
    unit: str | None,
    institution_id: int | None,
    password: str,
) -> User:
    if role == Role.INSTITUTION and (
        institution_id is None or session.get(Institution, institution_id) is None
    ):
        raise AppError("VALIDATION_ERROR", "Institution users need an existing institution", 422)
    if role == Role.CLEARANCE and not unit:
        raise AppError("VALIDATION_ERROR", "Clearance users need a unit", 422)
    row = User(
        name=name,
        email=email.lower(),
        role=role,
        unit=unit,
        institution_id=institution_id if role == Role.INSTITUTION else None,
        password_hash=hash_password(password),
    )
    session.add(row)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise AppError("CONFLICT", "email already registered", 409) from exc
    audit.write(
        session,
        actor_id=actor.id,
        action="user.create",
        entity="user",
        entity_id=row.id,
        new={"email": row.email, "role": role, "unit": unit, "institution_id": institution_id},
    )
    session.commit()
    return row


def set_user_active(session: Session, actor: User, user_id: int, active: bool, reason: str) -> User:
    row = session.get(User, user_id)
    if row is None:
        raise not_found("User")
    if row.id == actor.id and not active:
        raise AppError("CONFLICT", "You cannot deactivate yourself", 409)
    old = row.is_active
    row.is_active = active
    audit.write(
        session,
        actor_id=actor.id,
        action="user.activate" if active else "user.deactivate",
        entity="user",
        entity_id=row.id,
        old={"is_active": old},
        new={"is_active": active},
        reason=reason,
    )
    session.commit()
    return row
