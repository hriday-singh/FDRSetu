"""Worker side of stage 2: extract a document, store fields, update the instrument, queue checks.
OCR runs outside any database transaction."""

import logging

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import SessionLocal
from app.jobs.queue import enqueue
from app.models import Document, FieldExtract, Instrument, LetterResult
from app.models.enums import DocKind, DocStatus, OwnerType, ProcessingStatus, ReviewStatus
from app.pipeline import intake, letter
from app.pipeline.classify import classify
from app.pipeline.extract import extract
from app.pipeline.fields import needs_correction, parse_fields
from app.repositories import documents as repo
from app.rules.loader import views
from app.storage import vault

log = logging.getLogger(__name__)
EXTRACT_VERSION = "extract@1"


def refresh_processing_status(session: Session, instrument: Instrument) -> None:
    docs = repo.for_instrument(session, instrument.id)
    if any(d.processing_status in (DocStatus.QUEUED, DocStatus.EXTRACTING) for d in docs):
        instrument.processing_status = ProcessingStatus.EXTRACTING
        return
    fields = repo.fields_for(session, [d.id for d in docs])
    pending = any(f.review_status == ReviewStatus.NEEDS_CORRECTION for f in fields)
    instrument.processing_status = (
        ProcessingStatus.NEEDS_CORRECTION if pending else ProcessingStatus.READY_FOR_REVIEW
    )


def extract_document(document_id: int) -> None:
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return
        doc.processing_status = DocStatus.EXTRACTING
        if doc.owner_type == OwnerType.INSTRUMENT:
            inst = session.get(Instrument, doc.owner_id)
            if inst is not None:
                inst.processing_status = ProcessingStatus.EXTRACTING
        session.commit()
        vault_id, content_type = doc.vault_id, doc.content_type

    data = vault.get(vault_id)
    ex = extract(data, content_type)
    kind, score = classify(ex.text)
    fields = parse_fields(ex)
    meta = intake.pdf_meta(data) if content_type == "application/pdf" else None
    threshold = get_settings().critical_confidence_min

    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return
        session.execute(delete(FieldExtract).where(FieldExtract.document_id == doc.id))
        for f in fields:
            session.add(
                FieldExtract(
                    document_id=doc.id,
                    field_name=f.name,
                    raw_text=f.raw,
                    normalised=f.normalised,
                    page=f.page,
                    box=[round(v, 2) for v in f.box] if f.box else None,
                    confidence=round(f.confidence, 4),
                    method=f.method,
                    review_status=(
                        ReviewStatus.NEEDS_CORRECTION
                        if needs_correction(f, threshold)
                        else ReviewStatus.OK
                    ),
                )
            )
        session.execute(delete(LetterResult).where(LetterResult.document_id == doc.id))
        if DocKind.BANK_LETTER in (doc.kind, kind):
            check = letter.run(
                [letter.TextLine(ln.text, ln.page, ln.confidence) for ln in ex.lines],
                views(session)["letter_clauses"].params,
            )
            session.add_all(
                LetterResult(
                    document_id=doc.id,
                    clause_id=c.clause_id,
                    state=c.state,
                    quoted_text=c.quoted_text,
                    page=c.page,
                    rule_hit=c.rule_hit,
                )
                for c in check.clauses
            )
            if check.lien_amount is not None and not any(f.name == "lien_amount" for f in fields):
                session.add(
                    FieldExtract(
                        document_id=doc.id,
                        field_name="lien_amount",
                        raw_text=None,
                        normalised=str(check.lien_amount),
                        confidence=0.9,
                        method="letter",
                    )
                )
        doc.text = ex.text
        doc.phash = ex.phash
        doc.qr_token = ex.qr_tokens[0] if ex.qr_tokens else None
        doc.detected_kind = kind
        doc.kind_score = score
        doc.pdf_meta = meta
        doc.processing_status = DocStatus.DONE
        doc.error = None
        session.flush()

        if doc.owner_type == OwnerType.INSTRUMENT:
            inst = session.get(Instrument, doc.owner_id)
            if inst is not None:
                refresh_processing_status(session, inst)
                enqueue(session, "run_checks", {"instrument_id": inst.id})
                enqueue(session, "seal_check", {"document_id": doc.id})
        audit.write(
            session,
            actor_id=None,
            action="document.extracted",
            entity="document",
            entity_id=doc.id,
            new={
                "detected_kind": kind,
                "kind_score": score,
                "fields": {f.name: f.normalised for f in fields},
                "methods": sorted({f.method for f in fields}),
                "qr": bool(ex.qr_tokens),
            },
            rule_version=EXTRACT_VERSION,
        )
        session.commit()


def extraction_failed(document_id: int, error: str) -> None:
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            return
        doc.processing_status = DocStatus.FAILED
        doc.error = error[:2000]
        audit.write(
            session,
            actor_id=None,
            action="document.extract_failed",
            entity="document",
            entity_id=doc.id,
            new={"error": doc.error},
        )
        session.commit()
