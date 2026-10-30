from collections.abc import Sequence

from sqlalchemy import Select, case, select
from sqlalchemy.orm import Session

from app.deps import PageParams
from app.models import (
    Alert,
    AuditLog,
    BankConfirmation,
    CaseDecision,
    CaseNote,
    Instrument,
    LetterResult,
    ReleaseCase,
    User,
)
from app.models.enums import (
    DecisionStatus,
    Priority,
    ProcessingStatus,
    ReleaseStatus,
    ReviewWait,
)
from app.repositories import paginate, scope_institution

_RANK = case(
    {Priority.CRITICAL: 4, Priority.HIGH: 3, Priority.MEDIUM: 2, Priority.LOW: 1},
    value=Instrument.review_priority,
    else_=0,
)


def _release(statuses: Sequence[str]) -> Select[Instrument]:
    return (
        select(Instrument)
        .join(ReleaseCase, ReleaseCase.instrument_id == Instrument.id)
        .where(ReleaseCase.status.in_(statuses))
    )


QUEUES: dict[str, Select[Instrument]] = {
    "needs_correction": select(Instrument).where(
        Instrument.processing_status == ProcessingStatus.NEEDS_CORRECTION
    ),
    "needs_review": select(Instrument).where(
        Instrument.processing_status == ProcessingStatus.READY_FOR_REVIEW,
        Instrument.decision_status == DecisionStatus.UNDECIDED,
        Instrument.review_wait.is_(None),
    ),
    "awaiting_approval": select(Instrument).where(Instrument.review_wait == ReviewWait.APPROVAL),
    "awaiting_bank_reply": select(Instrument).where(
        Instrument.review_wait == ReviewWait.BANK_REPLY
    ),
    "awaiting_clearance": _release([ReleaseStatus.AWAITING_CLEARANCES]),
    "awaiting_order": _release([ReleaseStatus.AWAITING_ORDER]),
    "release_approval": _release([ReleaseStatus.AWAITING_APPROVAL, ReleaseStatus.REFUSED]),
}


def queue(
    session: Session, actor: User, name: str, page: PageParams
) -> tuple[list[Instrument], int]:
    stmt = scope_institution(QUEUES[name], actor, Instrument.institution_id)
    # Highest review priority first, then oldest first.
    return paginate(session, stmt.order_by(_RANK.desc(), Instrument.id), page)


def notes(session: Session, instrument_id: int) -> list[CaseNote]:
    stmt = select(CaseNote).where(CaseNote.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(CaseNote.id)))


def decisions(session: Session, instrument_id: int) -> list[CaseDecision]:
    stmt = select(CaseDecision).where(CaseDecision.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(CaseDecision.id)))


def letter_results(session: Session, document_ids: Sequence[int]) -> list[LetterResult]:
    if not document_ids:
        return []
    stmt = select(LetterResult).where(LetterResult.document_id.in_(document_ids))
    return list(session.scalars(stmt.order_by(LetterResult.document_id, LetterResult.id)))


def confirmations(session: Session, instrument_id: int) -> list[BankConfirmation]:
    stmt = select(BankConfirmation).where(BankConfirmation.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(BankConfirmation.id.desc())))


def alerts_for(session: Session, instrument_id: int) -> list[Alert]:
    stmt = select(Alert).where(Alert.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(Alert.id.desc())))


def timeline(session: Session, instrument_id: int, page: PageParams) -> tuple[list[AuditLog], int]:
    stmt = select(AuditLog).where(
        AuditLog.entity == "instrument", AuditLog.entity_id == str(instrument_id)
    )
    return paginate(session, stmt.order_by(AuditLog.id.desc()), page)
