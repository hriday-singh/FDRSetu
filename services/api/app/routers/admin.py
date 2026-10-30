from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends

from app.deps import DbSession, require_role
from app.models import User
from app.models.enums import STAFF_ROLES, Role
from app.schemas.admin import (
    BankContactIn,
    BankContactOut,
    ReasonIn,
    RuleOut,
    RuleStatusIn,
    TrustedKeyIn,
    TrustedKeyOut,
    UserIn,
    UserOut,
)
from app.services import admin as service
from app.services import confirmation
from app.services import settings as app_settings

router = APIRouter(tags=["admin"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
Admin = Annotated[User, Depends(require_role(Role.ADMIN))]
KeyReader = Annotated[User, Depends(require_role(Role.ADMIN, Role.AUDITOR))]
Staff = Annotated[User, Depends(require_role(*STAFF_ROLES))]


@router.get("/rules")
def list_rules(session: DbSession, user: AnyUser) -> list[RuleOut]:
    return [RuleOut(**asdict(r)) for r in service.list_rules(session)]


@router.get("/rules/{rule_id}")
def get_rule(rule_id: str, session: DbSession, user: AnyUser) -> RuleOut:
    return RuleOut(**asdict(service.get_rule(session, rule_id)))


@router.post("/rules/{rule_id}/status")
def set_rule_status(rule_id: str, body: RuleStatusIn, session: DbSession, user: Admin) -> RuleOut:
    view = service.set_rule_status(session, user, rule_id, body.status, body.reason)
    return RuleOut(**asdict(view))


@router.get("/admin/trusted-keys")
def list_keys(session: DbSession, user: KeyReader) -> list[TrustedKeyOut]:
    return [TrustedKeyOut.model_validate(k) for k in service.list_keys(session)]


@router.post("/admin/trusted-keys", status_code=201)
def add_key(body: TrustedKeyIn, session: DbSession, user: Admin) -> TrustedKeyOut:
    row = service.add_key(session, user, body.bank_id, body.key_id, body.public_key)
    return TrustedKeyOut.model_validate(row)


@router.post("/admin/trusted-keys/{key_pk}/revoke")
def revoke_key(key_pk: int, body: ReasonIn, session: DbSession, user: Admin) -> TrustedKeyOut:
    return TrustedKeyOut.model_validate(service.revoke_key(session, user, key_pk, body.reason))


@router.get("/admin/settings")
def get_settings(session: DbSession, user: AnyUser) -> app_settings.AppSettings:
    return app_settings.load(session)


@router.put("/admin/settings")
def update_settings(
    body: app_settings.AppSettingsPatch, session: DbSession, user: Admin
) -> app_settings.AppSettings:
    return app_settings.update(session, user, body)


@router.get("/admin/bank-contacts")
def list_contacts(session: DbSession, user: Staff) -> list[BankContactOut]:
    return [BankContactOut.model_validate(c) for c in confirmation.list_contacts(session)]


@router.post("/admin/bank-contacts", status_code=201)
def add_contact(body: BankContactIn, session: DbSession, user: Admin) -> BankContactOut:
    return BankContactOut.model_validate(
        confirmation.save_contact(session, user, body.model_dump())
    )


@router.put("/admin/bank-contacts/{contact_id}")
def update_contact(
    contact_id: int, body: BankContactIn, session: DbSession, user: Admin
) -> BankContactOut:
    row = confirmation.save_contact(session, user, body.model_dump(), contact_id)
    return BankContactOut.model_validate(row)


@router.get("/admin/users")
def list_users(session: DbSession, user: KeyReader) -> list[UserOut]:
    return [UserOut.model_validate(u) for u in service.list_users(session)]


@router.post("/admin/users", status_code=201)
def create_user(body: UserIn, session: DbSession, user: Admin) -> UserOut:
    row = service.create_user(session, user, **body.model_dump())
    return UserOut.model_validate(row)


@router.post("/admin/users/{user_id}/deactivate")
def deactivate_user(user_id: int, body: ReasonIn, session: DbSession, user: Admin) -> UserOut:
    return UserOut.model_validate(
        service.set_user_active(session, user, user_id, False, body.reason)
    )


@router.post("/admin/users/{user_id}/activate")
def activate_user(user_id: int, body: ReasonIn, session: DbSession, user: Admin) -> UserOut:
    return UserOut.model_validate(
        service.set_user_active(session, user, user_id, True, body.reason)
    )
