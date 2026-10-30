"""Institutions, applications and instruments: create, read, renewal chain."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import audit
from app.deps import PageParams
from app.errors import AppError, not_found
from app.models import Application, Institution, Instrument, User
from app.models.enums import LifecycleStatus, Role
from app.pipeline.normalise import bank_key, normalise_number
from app.repositories import records as repo
from app.schemas.records import (
    ApplicationIn,
    InstitutionIn,
    InstrumentFilters,
    InstrumentIn,
    RenewalIn,
)


def _owner_institution(session: Session, actor: User, requested: int | None) -> int:
    """Institution users always act for their own institution; staff must name one."""
    if actor.role == Role.INSTITUTION:
        assert actor.institution_id is not None  # guaranteed by a DB check constraint
        return actor.institution_id
    if requested is None or session.get(Institution, requested) is None:
        raise AppError("VALIDATION_ERROR", "institution_id is required and must exist", 422)
    return requested


# ---------- institutions ----------


def list_institutions(
    session: Session, actor: User, page: PageParams
) -> tuple[list[Institution], int]:
    return repo.institutions(session, actor, page)


def get_institution(session: Session, actor: User, institution_id: int) -> Institution:
    inst = repo.institution(session, actor, institution_id)
    if inst is None:
        raise not_found("Institution")
    return inst


def create_institution(session: Session, actor: User, body: InstitutionIn) -> Institution:
    inst = Institution(**body.model_dump())
    session.add(inst)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise AppError("CONFLICT", "permanent_id already exists", 409) from exc
    audit.write(
        session,
        actor_id=actor.id,
        action="institution.create",
        entity="institution",
        entity_id=inst.id,
        new=body.model_dump(),
    )
    session.commit()
    return inst


# ---------- applications ----------


def list_applications(
    session: Session, actor: User, page: PageParams, institution_id: int | None
) -> tuple[list[Application], int]:
    return repo.applications(session, actor, page, institution_id)


def get_application(session: Session, actor: User, application_id: int) -> Application:
    app_row = repo.application(session, actor, application_id)
    if app_row is None:
        raise not_found("Application")
    return app_row


def create_application(session: Session, actor: User, body: ApplicationIn) -> Application:
    data = body.model_dump()
    data["institution_id"] = _owner_institution(session, actor, body.institution_id)
    row = Application(**data, created_by=actor.id)
    session.add(row)
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action="application.create",
        entity="application",
        entity_id=row.id,
        new=data,
    )
    session.commit()
    return row


# ---------- instruments ----------


def list_instruments(
    session: Session, actor: User, filters: InstrumentFilters, page: PageParams
) -> tuple[list[Instrument], int]:
    return repo.instruments(session, actor, filters, page)


def get_instrument(session: Session, actor: User, instrument_id: int) -> Instrument:
    inst = repo.instrument(session, actor, instrument_id)
    if inst is None:
        raise not_found("Instrument")
    return inst


def _new_instrument(session: Session, actor: User, body: InstrumentIn) -> Instrument:
    data = body.model_dump(exclude={"reason"})
    data["institution_id"] = _owner_institution(session, actor, body.institution_id)
    if body.application_id is not None:
        application = repo.application(session, actor, body.application_id)
        if application is None or application.institution_id != data["institution_id"]:
            raise AppError("VALIDATION_ERROR", "application_id does not belong to institution", 422)
    row = Instrument(
        **data,
        bank_key=bank_key(body.ifsc, body.bank),
        number_norm=normalise_number(body.number),
        submitted_by=actor.id,
    )
    session.add(row)
    session.flush()
    return row


def create_instrument(session: Session, actor: User, body: InstrumentIn) -> Instrument:
    row = _new_instrument(session, actor, body)
    audit.write(
        session,
        actor_id=actor.id,
        action="instrument.create",
        entity="instrument",
        entity_id=row.id,
        new=body.model_dump(),
    )
    session.commit()
    return row


def chain(session: Session, actor: User, instrument_id: int) -> list[Instrument]:
    return repo.chain(session, get_instrument(session, actor, instrument_id))


def renew(session: Session, actor: User, parent_id: int, body: RenewalIn) -> Instrument:
    parent = get_instrument(session, actor, parent_id)
    if body.institution_id is not None and body.institution_id != parent.institution_id:
        raise AppError("VALIDATION_ERROR", "renewal must stay with the same institution", 422)
    body = body.model_copy(update={"institution_id": parent.institution_id})
    row = _new_instrument(session, actor, body)
    row.parent_instrument_id = parent.id
    row.renewal_reason = body.reason
    old_lifecycle = parent.lifecycle_status
    if parent.lifecycle_status is not None:
        parent.lifecycle_status = LifecycleStatus.RENEWED
    audit.write(
        session,
        actor_id=actor.id,
        action="instrument.renew",
        entity="instrument",
        entity_id=row.id,
        old={"parent_id": parent.id, "parent_lifecycle": old_lifecycle},
        new=body.model_dump(),
        reason=body.reason,
    )
    session.commit()
    return row
