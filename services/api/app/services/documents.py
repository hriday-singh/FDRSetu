"""Upload (stage 1 intake), retrieval and page images."""

from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.errors import AppError, not_found
from app.jobs.queue import enqueue
from app.models import CheckResult, Document, User
from app.models.enums import DocKind, OwnerType, Role, Severity
from app.pipeline import intake
from app.repositories import documents as repo
from app.storage import vault

INTAKE_RULE_VERSION = "intake@1"


def _check_owner(session: Session, actor: User, owner_type: str, owner_id: int) -> int:
    institution_id = repo.owner_institution(session, owner_type, owner_id)
    if institution_id is None or (
        actor.role == Role.INSTITUTION and institution_id != actor.institution_id
    ):
        raise not_found(owner_type.replace("_", " ").capitalize())
    return institution_id


def upload(
    session: Session,
    actor: User,
    *,
    data: bytes,
    filename: str,
    owner_type: OwnerType,
    owner_id: int,
    kind: DocKind,
) -> tuple[Document, list[Document]]:
    """Store the file encrypted, record it and queue extraction. Returns (doc, exact duplicates)."""
    settings = get_settings()
    _check_owner(session, actor, owner_type, owner_id)
    if len(data) > settings.upload_max_mb * 1024 * 1024:
        raise AppError("FILE_TOO_LARGE", f"File is over {settings.upload_max_mb} MB", 413)
    content_type = intake.sniff_type(data)
    if content_type is None:
        raise AppError("UNSUPPORTED_TYPE", "Only PDF, JPEG and PNG files are accepted", 415)
    try:
        pages = intake.count_pages(data, content_type)
    except ValueError as exc:
        raise AppError("UNREADABLE_FILE", str(exc), 422) from exc
    if pages > settings.upload_max_pages:
        raise AppError("TOO_MANY_PAGES", f"File has over {settings.upload_max_pages} pages", 413)
    digest = intake.sha256(data)

    # File write happens before the transaction; an orphan file is harmless, a lost one is not.
    vault_id = vault.put(data)

    doc = Document(
        owner_type=owner_type,
        owner_id=owner_id,
        kind=kind,
        filename=filename[-255:] or "upload",
        content_type=content_type,
        size=len(data),
        sha256=digest,
        pages=pages,
        vault_id=vault_id,
        version=repo.next_version(session, owner_type, owner_id, kind),
        uploaded_by=actor.id,
    )
    session.add(doc)
    session.flush()
    duplicates = repo.same_hash(session, digest, exclude_id=doc.id)
    if duplicates and owner_type == OwnerType.INSTRUMENT:
        session.add(
            CheckResult(
                instrument_id=owner_id,
                stage="intake",
                rule_id="duplicate_sha256",
                rule_version=INTAKE_RULE_VERSION,
                outcome="duplicate",
                severity=Severity.MEDIUM,
                message="Exact same file was uploaded before",
                evidence_json={
                    "document_id": doc.id,
                    "matches": [
                        {"document_id": d.id, "owner_type": d.owner_type, "owner_id": d.owner_id}
                        for d in duplicates
                    ],
                },
            )
        )
    enqueue(session, "extract_document", {"document_id": doc.id})
    audit.write(
        session,
        actor_id=actor.id,
        action="document.upload",
        entity="document",
        entity_id=doc.id,
        new={
            "owner_type": owner_type,
            "owner_id": owner_id,
            "kind": kind,
            "sha256": digest,
            "pages": pages,
            "duplicates": [d.id for d in duplicates],
        },
        rule_version=INTAKE_RULE_VERSION,
    )
    session.commit()
    return doc, duplicates


def get(session: Session, actor: User, document_id: int) -> Document:
    doc = session.get(Document, document_id)
    if doc is None:
        raise not_found("Document")
    institution_id = repo.owner_institution(session, doc.owner_type, doc.owner_id)
    if actor.role == Role.INSTITUTION and institution_id != actor.institution_id:
        raise not_found("Document")
    return doc


def file_bytes(session: Session, actor: User, document_id: int) -> tuple[Document, bytes]:
    doc = get(session, actor, document_id)
    audit.write(
        session, actor_id=actor.id, action="document.download", entity="document", entity_id=doc.id
    )
    session.commit()
    return doc, vault.get(doc.vault_id)


def page_png(session: Session, actor: User, document_id: int, page: int) -> bytes:
    doc = get(session, actor, document_id)
    if not 1 <= page <= doc.pages:
        raise not_found("Page")
    cache_name = f"{doc.vault_id}.p{page}"
    if vault.exists(cache_name):
        return vault.get(cache_name)
    with intake.open_doc(vault.get(doc.vault_id), doc.content_type) as pdf:
        png: bytes = pdf[page - 1].get_pixmap(dpi=150).tobytes("png")
    vault.put(png, cache_name)
    return png
