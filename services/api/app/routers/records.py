from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.deps import DbSession, Paging, require_role
from app.models import User
from app.models.enums import Role
from app.schemas import Page
from app.schemas.records import (
    ApplicationIn,
    ApplicationOut,
    InstitutionIn,
    InstitutionOut,
    InstrumentFilters,
    InstrumentIn,
    InstrumentOut,
    RenewalIn,
)
from app.services import records as service

router = APIRouter(tags=["records"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
Admin = Annotated[User, Depends(require_role(Role.ADMIN))]
Submitter = Annotated[User, Depends(require_role(Role.INSTITUTION, Role.SCRUTINY, Role.ADMIN))]


@router.get("/institutions")
def list_institutions(session: DbSession, user: AnyUser, page: Paging) -> Page[InstitutionOut]:
    items, total = service.list_institutions(session, user, page)
    return Page(
        items=[InstitutionOut.model_validate(i) for i in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/institutions/{institution_id}")
def get_institution(institution_id: int, session: DbSession, user: AnyUser) -> InstitutionOut:
    return InstitutionOut.model_validate(service.get_institution(session, user, institution_id))


@router.post("/institutions", status_code=201)
def create_institution(body: InstitutionIn, session: DbSession, user: Admin) -> InstitutionOut:
    return InstitutionOut.model_validate(service.create_institution(session, user, body))


@router.get("/applications")
def list_applications(
    session: DbSession, user: AnyUser, page: Paging, institution_id: int | None = None
) -> Page[ApplicationOut]:
    items, total = service.list_applications(session, user, page, institution_id)
    return Page(
        items=[ApplicationOut.model_validate(i) for i in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/applications", status_code=201)
def create_application(body: ApplicationIn, session: DbSession, user: Submitter) -> ApplicationOut:
    return ApplicationOut.model_validate(service.create_application(session, user, body))


@router.get("/applications/{application_id}")
def get_application(application_id: int, session: DbSession, user: AnyUser) -> ApplicationOut:
    return ApplicationOut.model_validate(service.get_application(session, user, application_id))


@router.get("/instruments")
def list_instruments(
    session: DbSession,
    user: AnyUser,
    page: Paging,
    filters: Annotated[InstrumentFilters, Query()],
) -> Page[InstrumentOut]:
    items, total = service.list_instruments(session, user, filters, page)
    return Page(
        items=[InstrumentOut.model_validate(i) for i in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/instruments", status_code=201)
def create_instrument(body: InstrumentIn, session: DbSession, user: Submitter) -> InstrumentOut:
    return InstrumentOut.model_validate(service.create_instrument(session, user, body))


@router.get("/instruments/{instrument_id}")
def get_instrument(instrument_id: int, session: DbSession, user: AnyUser) -> InstrumentOut:
    return InstrumentOut.model_validate(service.get_instrument(session, user, instrument_id))


@router.get("/instruments/{instrument_id}/chain")
def get_chain(instrument_id: int, session: DbSession, user: AnyUser) -> list[InstrumentOut]:
    return [InstrumentOut.model_validate(i) for i in service.chain(session, user, instrument_id)]


@router.post("/instruments/{instrument_id}/renewal", status_code=201)
def renew(
    instrument_id: int, body: RenewalIn, session: DbSession, user: Submitter
) -> InstrumentOut:
    return InstrumentOut.model_validate(service.renew(session, user, instrument_id, body))
