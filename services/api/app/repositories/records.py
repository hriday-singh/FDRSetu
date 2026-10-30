from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.deps import PageParams
from app.models import Application, Institution, Instrument, User
from app.pipeline.normalise import normalise_number
from app.repositories import paginate, scope_institution
from app.schemas.records import InstrumentFilters


def institutions(session: Session, actor: User, page: PageParams) -> tuple[list[Institution], int]:
    stmt = scope_institution(select(Institution), actor, Institution.id).order_by(Institution.id)
    return paginate(session, stmt, page)


def institution(session: Session, actor: User, institution_id: int) -> Institution | None:
    stmt = scope_institution(select(Institution), actor, Institution.id)
    return session.scalar(stmt.where(Institution.id == institution_id))


def applications(
    session: Session, actor: User, page: PageParams, institution_id: int | None = None
) -> tuple[list[Application], int]:
    stmt = scope_institution(select(Application), actor, Application.institution_id)
    if institution_id is not None:
        stmt = stmt.where(Application.institution_id == institution_id)
    return paginate(session, stmt.order_by(Application.id.desc()), page)


def application(session: Session, actor: User, application_id: int) -> Application | None:
    stmt = scope_institution(select(Application), actor, Application.institution_id)
    return session.scalar(stmt.where(Application.id == application_id))


def instruments(
    session: Session, actor: User, f: InstrumentFilters, page: PageParams
) -> tuple[list[Instrument], int]:
    stmt = scope_institution(select(Instrument), actor, Instrument.institution_id)
    exact = {
        Instrument.institution_id: f.institution_id,
        Instrument.application_id: f.application_id,
        Instrument.route: f.route,
        Instrument.lifecycle_status: f.lifecycle_status,
        Instrument.processing_status: f.processing_status,
        Instrument.confirmation_status: f.confirmation_status,
        Instrument.decision_status: f.decision_status,
    }
    for column, value in exact.items():
        if value is not None:
            stmt = stmt.where(column == value)
    if f.bank:
        stmt = stmt.where(Instrument.bank.icontains(f.bank, autoescape=True))
    if f.number:
        stmt = stmt.where(
            or_(
                Instrument.number_norm == normalise_number(f.number),
                Instrument.number.icontains(f.number, autoescape=True),
            )
        )
    if f.min_principal is not None:
        stmt = stmt.where(Instrument.principal >= f.min_principal)
    if f.max_principal is not None:
        stmt = stmt.where(Instrument.principal <= f.max_principal)
    if f.maturity_from:
        stmt = stmt.where(Instrument.maturity_date >= f.maturity_from)
    if f.maturity_to:
        stmt = stmt.where(Instrument.maturity_date <= f.maturity_to)
    return paginate(session, stmt.order_by(Instrument.id.desc()), page)


def instrument(session: Session, actor: User, instrument_id: int) -> Instrument | None:
    stmt = scope_institution(select(Instrument), actor, Instrument.institution_id)
    return session.scalar(stmt.where(Instrument.id == instrument_id))


def chain(session: Session, start: Instrument) -> list[Instrument]:
    """Every instrument linked to start through parent_instrument_id, oldest first."""
    root = start
    seen = {root.id}
    while root.parent_instrument_id is not None:
        parent = session.get(Instrument, root.parent_instrument_id)
        if parent is None or parent.id in seen:
            break
        seen.add(parent.id)
        root = parent
    out, frontier = [root], [root.id]
    # ponytail: one query per generation; chains are a handful of renewals long
    while frontier:
        children = list(
            session.scalars(
                select(Instrument)
                .where(Instrument.parent_instrument_id.in_(frontier))
                .order_by(Instrument.id)
            )
        )
        out.extend(children)
        frontier = [c.id for c in children]
    return out
