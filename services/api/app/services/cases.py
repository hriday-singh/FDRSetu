"""Case view (one instrument with its evidence) and reviewer field correction."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.db import utcnow
from app.deps import PageParams
from app.errors import AppError, not_found
from app.jobs.queue import enqueue
from app.models import (
    Alert,
    AuditLog,
    BankConfirmation,
    CaseDecision,
    CaseNote,
    CheckResult,
    Document,
    FieldExtract,
    Instrument,
    Job,
    LetterResult,
    SealCheck,
    User,
)
from app.models.enums import OwnerType, ReviewStatus
from app.pipeline import fields as field_parsers
from app.repositories import documents as docs_repo
from app.repositories import queues as queues_repo
from app.services.extraction import refresh_processing_status
from app.services.records import get_instrument


@dataclass(frozen=True)
class Case:
    instrument: Instrument
    documents: list[Document]
    fields: list[FieldExtract]
    checks: list[CheckResult]
    seal_checks: list[SealCheck]
    letter_results: list[LetterResult]
    notes: list[CaseNote]
    decisions: list[CaseDecision]
    confirmations: list[BankConfirmation]
    alerts: list[Alert]


_PARSERS = {name: parse for name, _, parse, _ in field_parsers.SPECS}


def get_case(session: Session, actor: User, instrument_id: int) -> Case:
    inst = get_instrument(session, actor, instrument_id)
    docs = docs_repo.for_instrument(session, inst.id)
    return Case(
        instrument=inst,
        documents=docs,
        fields=docs_repo.fields_for(session, [d.id for d in docs]),
        checks=docs_repo.checks_for(session, inst.id),
        seal_checks=docs_repo.seals_for(session, inst.id),
        letter_results=queues_repo.letter_results(session, [d.id for d in docs]),
        notes=queues_repo.notes(session, inst.id),
        decisions=queues_repo.decisions(session, inst.id),
        confirmations=queues_repo.confirmations(session, inst.id),
        alerts=queues_repo.alerts_for(session, inst.id),
    )


def timeline(
    session: Session, actor: User, instrument_id: int, page: PageParams
) -> tuple[list[AuditLog], int]:
    inst = get_instrument(session, actor, instrument_id)
    return queues_repo.timeline(session, inst.id, page)


def queue(
    session: Session, actor: User, name: str, page: PageParams
) -> tuple[list[Instrument], int]:
    if name not in queues_repo.QUEUES:
        raise not_found("Queue")
    return queues_repo.queue(session, actor, name, page)


def correct_field(
    session: Session,
    actor: User,
    instrument_id: int,
    field_name: str,
    document_id: int,
    value: str,
    reason: str,
) -> FieldExtract:
    inst = get_instrument(session, actor, instrument_id)
    doc = session.get(Document, document_id)
    if doc is None or doc.owner_type != OwnerType.INSTRUMENT or doc.owner_id != inst.id:
        raise not_found("Document")
    parse = _PARSERS.get(field_name)
    if parse is None:
        raise AppError("VALIDATION_ERROR", f"unknown field {field_name}", 422)
    normalised = parse(value)
    if normalised is None:
        raise AppError("VALIDATION_ERROR", f"'{value}' is not a valid {field_name}", 422)

    row = session.scalar(
        select(FieldExtract).where(
            FieldExtract.document_id == doc.id, FieldExtract.field_name == field_name
        )
    )
    old = None
    if row is None:  # the reviewer supplies a field extraction missed
        row = FieldExtract(
            document_id=doc.id,
            field_name=field_name,
            raw_text=None,
            normalised=None,
            confidence=0.0,
            method="manual",
        )
        session.add(row)
    else:
        old = {
            "normalised": row.normalised,
            "corrected_value": row.corrected_value,
            "confidence": row.confidence,
        }
    # The original stays in `normalised`; the correction sits next to it.
    row.corrected_value = normalised
    row.corrected_by = actor.id
    row.corrected_reason = reason
    row.corrected_at = utcnow()
    row.review_status = ReviewStatus.CORRECTED
    session.flush()
    refresh_processing_status(session, inst)
    enqueue(session, "run_checks", {"instrument_id": inst.id})
    enqueue(session, "seal_check", {"document_id": doc.id})
    audit.write(
        session,
        actor_id=actor.id,
        action="field.correct",
        entity="field_extract",
        entity_id=row.id,
        old=old,
        new={"field": field_name, "value": normalised},
        reason=reason,
    )
    session.commit()
    return row


def requeue_seal_checks(session: Session, actor: User, instrument_id: int) -> list[Job]:
    inst = get_instrument(session, actor, instrument_id)
    jobs = [
        enqueue(session, "seal_check", {"document_id": d.id})
        for d in docs_repo.for_instrument(session, inst.id)
    ]
    audit.write(
        session,
        actor_id=actor.id,
        action="seal.requested",
        entity="instrument",
        entity_id=inst.id,
        new={"jobs": [j.id for j in jobs]},
    )
    session.commit()
    return jobs


def rerun_checks(session: Session, actor: User, instrument_id: int) -> Job:
    inst = get_instrument(session, actor, instrument_id)
    job = enqueue(session, "run_checks", {"instrument_id": inst.id})
    audit.write(
        session,
        actor_id=actor.id,
        action="checks.requested",
        entity="instrument",
        entity_id=inst.id,
    )
    session.commit()
    return job
