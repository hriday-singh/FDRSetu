from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Application,
    CheckResult,
    Document,
    FieldExtract,
    Instrument,
    ReleaseCase,
    SealCheck,
)
from app.models.enums import OwnerType


def owner_institution(session: Session, owner_type: str, owner_id: int) -> int | None:
    if owner_type == OwnerType.INSTRUMENT:
        stmt = select(Instrument.institution_id).where(Instrument.id == owner_id)
    elif owner_type == OwnerType.APPLICATION:
        stmt = select(Application.institution_id).where(Application.id == owner_id)
    else:
        stmt = (
            select(Instrument.institution_id)
            .join(ReleaseCase, ReleaseCase.instrument_id == Instrument.id)
            .where(ReleaseCase.id == owner_id)
        )
    return session.scalar(stmt)


def next_version(session: Session, owner_type: str, owner_id: int, kind: str) -> int:
    current = session.scalar(
        select(func.max(Document.version)).where(
            Document.owner_type == owner_type, Document.owner_id == owner_id, Document.kind == kind
        )
    )
    return (current or 0) + 1


def same_hash(session: Session, sha256: str, exclude_id: int | None = None) -> list[Document]:
    stmt = select(Document).where(Document.sha256 == sha256)
    if exclude_id is not None:
        stmt = stmt.where(Document.id != exclude_id)
    return list(session.scalars(stmt.order_by(Document.id)))


def for_instrument(session: Session, instrument_id: int) -> list[Document]:
    stmt = select(Document).where(
        Document.owner_type == OwnerType.INSTRUMENT, Document.owner_id == instrument_id
    )
    return list(session.scalars(stmt.order_by(Document.id)))


def fields_for(session: Session, document_ids: Sequence[int]) -> list[FieldExtract]:
    if not document_ids:
        return []
    stmt = select(FieldExtract).where(FieldExtract.document_id.in_(document_ids))
    return list(session.scalars(stmt.order_by(FieldExtract.document_id, FieldExtract.id)))


def checks_for(session: Session, instrument_id: int) -> list[CheckResult]:
    stmt = select(CheckResult).where(CheckResult.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(CheckResult.id)))


def seals_for(session: Session, instrument_id: int) -> list[SealCheck]:
    stmt = select(SealCheck).where(SealCheck.instrument_id == instrument_id)
    return list(session.scalars(stmt.order_by(SealCheck.id.desc())))


def similar_candidates(
    session: Session, kind: str | None, exclude_owner: int, limit: int
) -> list[Document]:
    """Recent documents of the same detected kind on other instruments, for text and image
    similarity."""
    # ponytail: linear scan over the latest `limit` docs; add a MinHash/LSH index past ~100k docs
    stmt = select(Document).where(
        Document.owner_type == OwnerType.INSTRUMENT,
        Document.owner_id != exclude_owner,
        Document.text.is_not(None),
    )
    if kind is not None:
        stmt = stmt.where(Document.detected_kind == kind)
    return list(session.scalars(stmt.order_by(Document.id.desc()).limit(limit)))
