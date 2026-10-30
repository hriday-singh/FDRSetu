from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.deps import PageParams
from app.models import Clearance, Document, Instrument, OrderRecord, ReleaseCase, User
from app.models.enums import OwnerType
from app.repositories import paginate, scope_institution


def _scoped(actor: User) -> Select[ReleaseCase]:
    return scope_institution(
        select(ReleaseCase).join(Instrument, Instrument.id == ReleaseCase.instrument_id),
        actor,
        Instrument.institution_id,
    )


def get(session: Session, actor: User, case_id: int) -> ReleaseCase | None:
    return session.scalar(_scoped(actor).where(ReleaseCase.id == case_id))


def listing(
    session: Session, actor: User, page: PageParams, status: str | None
) -> tuple[list[ReleaseCase], int]:
    stmt = _scoped(actor)
    if status:
        stmt = stmt.where(ReleaseCase.status == status)
    return paginate(session, stmt.order_by(ReleaseCase.id.desc()), page)


def open_case(session: Session, instrument_id: int, closed: str) -> ReleaseCase | None:
    return session.scalar(
        select(ReleaseCase).where(
            ReleaseCase.instrument_id == instrument_id, ReleaseCase.status != closed
        )
    )


def clearances(session: Session, case_id: int) -> list[Clearance]:
    stmt = select(Clearance).where(Clearance.release_case_id == case_id)
    return list(session.scalars(stmt.order_by(Clearance.id)))


def orders(session: Session, case_id: int) -> list[OrderRecord]:
    stmt = select(OrderRecord).where(OrderRecord.release_case_id == case_id)
    return list(session.scalars(stmt.order_by(OrderRecord.id)))


def documents(session: Session, case_id: int) -> list[Document]:
    stmt = select(Document).where(
        Document.owner_type == OwnerType.RELEASE_CASE, Document.owner_id == case_id
    )
    return list(session.scalars(stmt.order_by(Document.id)))
