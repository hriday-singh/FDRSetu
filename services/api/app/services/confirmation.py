"""Manual bank confirmation: contact book, request letter PDF with a reference number, and the
logged reply. A reply confirms only when it comes from the bank office's official domain."""

from datetime import date

import pymupdf
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.db import utcnow
from app.errors import AppError, not_found
from app.models import BankConfirmation, BankContact, Document, Instrument, User
from app.models.enums import ConfirmationStatus, DecisionStatus, OwnerType, ReviewWait
from app.services.records import get_instrument

REQUESTED = "requested"


# ---------- contact book (admin) ----------


def list_contacts(session: Session) -> list[BankContact]:
    return list(session.scalars(select(BankContact).order_by(BankContact.bank, BankContact.id)))


def save_contact(
    session: Session, actor: User, data: dict[str, str | None], contact_id: int | None = None
) -> BankContact:
    row = session.get(BankContact, contact_id) if contact_id else BankContact()
    if row is None:
        raise not_found("Bank contact")
    old = {k: getattr(row, k) for k in data} if contact_id else None
    for k, v in data.items():
        setattr(row, k, v.lower() if k == "official_domain" and v else v)
    session.add(row)
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action="bank_contact.save",
        entity="bank_contact",
        entity_id=row.id,
        old=old,
        new=data,
    )
    session.commit()
    return row


# ---------- request ----------


def _reference(row: BankConfirmation) -> str:
    return f"FDRS/CONF/{utcnow():%Y}/{row.id:06d}"


def render_request(inst: Instrument, contact: BankContact | None, row: BankConfirmation) -> bytes:
    """The request letter. Synthetic prototype: watermarked and labelled."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 40), "FDR Setu prototype - SYNTHETIC TEST DATA", fontsize=9)
    page.insert_text((50, 70), "Request for confirmation of deposit and lien", fontsize=15)
    page.insert_text((50, 95), f"Reference: {row.request_ref}", fontsize=10)
    page.insert_text((50, 110), f"Date: {(row.requested_at or utcnow()):%d %b %Y}", fontsize=10)
    to = (
        ", ".join(x for x in (contact.officer, contact.office, contact.bank) if x)
        if contact
        else (inst.bank or "The Branch Manager")
    )
    page.insert_text((50, 140), f"To: {to}", fontsize=10)
    body = (
        f"Please confirm, from your branch records, the deposit below and the lien in favour of "
        f"AICTE. Kindly reply quoting reference {row.request_ref}, from your official e-mail "
        f"domain, stating the status as of the date of your reply.\n\n"
        f"Bank: {inst.bank or '-'}   Branch: {inst.branch or '-'}   IFSC: {inst.ifsc or '-'}\n"
        f"Instrument number: {inst.number or '-'}\n"
        f"Holders: {', '.join(inst.holders) or '-'}\n"
        f"Principal (paise): {inst.principal}\n"
        f"Issue date: {inst.issue_date or '-'}   Maturity date: {inst.maturity_date or '-'}\n"
        f"Lien beneficiary: {inst.lien_beneficiary or '-'}   "
        f"Lien amount (paise): {inst.lien_amount if inst.lien_amount is not None else '-'}\n\n"
        "Please confirm: (1) the deposit is genuine and active; (2) the lien is recorded; "
        "(3) no loan, overdraft or facility has been granted against it."
    )
    page.insert_textbox(pymupdf.Rect(50, 170, 545, 700), body, fontsize=10, lineheight=1.4)
    data: bytes = doc.tobytes()
    return data


def request(
    session: Session, actor: User, instrument_id: int, contact_id: int | None
) -> tuple[BankConfirmation, bytes]:
    inst = get_instrument(session, actor, instrument_id)
    contact = session.get(BankContact, contact_id) if contact_id else None
    if contact_id and contact is None:
        raise not_found("Bank contact")
    row = BankConfirmation(
        instrument_id=inst.id,
        status=REQUESTED,
        source="manual",
        contact_id=contact_id,
        requested_at=utcnow(),
    )
    session.add(row)
    session.flush()
    row.request_ref = _reference(row)
    if inst.decision_status == DecisionStatus.UNDECIDED and inst.review_wait is None:
        inst.review_wait = ReviewWait.BANK_REPLY
    audit.write(
        session,
        actor_id=actor.id,
        action="confirmation.request",
        entity="instrument",
        entity_id=inst.id,
        new={"confirmation_id": row.id, "request_ref": row.request_ref, "contact_id": contact_id},
    )
    session.commit()
    return row, render_request(inst, contact, row)


def request_pdf(session: Session, actor: User, confirmation_id: int) -> tuple[str, bytes]:
    row = session.get(BankConfirmation, confirmation_id)
    if row is None or row.request_ref is None:
        raise not_found("Confirmation request")
    inst = get_instrument(session, actor, row.instrument_id)  # scope check
    contact = session.get(BankContact, row.contact_id) if row.contact_id else None
    return row.request_ref, render_request(inst, contact, row)


# ---------- reply ----------


def _domain(sender: str) -> str:
    return sender.rsplit("@", 1)[-1].strip().lower()


def reply(
    session: Session,
    actor: User,
    instrument_id: int,
    *,
    confirmation_id: int,
    outcome: str,
    reply_from: str,
    channel: str,
    reply_date: date,
    as_of_date: date,
    scope: str,
    evidence_document_id: int | None,
) -> BankConfirmation:
    inst = get_instrument(session, actor, instrument_id)
    row = session.get(BankConfirmation, confirmation_id)
    if row is None or row.instrument_id != inst.id or row.status != REQUESTED:
        raise AppError("CONFLICT", "No open confirmation request with that id", 409)
    if evidence_document_id is not None:
        doc = session.get(Document, evidence_document_id)
        if doc is None or doc.owner_type != OwnerType.INSTRUMENT or doc.owner_id != inst.id:
            raise AppError("VALIDATION_ERROR", "Evidence must be a document on this case", 422)
    contact = session.get(BankContact, row.contact_id) if row.contact_id else None
    domain = _domain(reply_from)
    expected = contact.official_domain if contact else None
    official = bool(expected) and (domain == expected or domain.endswith(f".{expected}"))
    row.reply_from, row.reply_domain, row.channel = reply_from, domain, channel
    row.reply_date, row.as_of_date, row.scope = reply_date, as_of_date, scope
    row.evidence_document_id = evidence_document_id
    old = inst.confirmation_status
    if outcome == "discrepancy":
        row.status = "discrepancy"
        inst.confirmation_status = ConfirmationStatus.DISCREPANCY
    elif official:
        row.status = "confirmed"
        if old != ConfirmationStatus.DISCREPANCY:
            inst.confirmation_status = ConfirmationStatus.CONFIRMED_MANUAL
    else:
        # Logged, but a reply from an unofficial domain never confirms anything.
        row.status = "unverified_sender"
    if inst.review_wait == ReviewWait.BANK_REPLY:
        inst.review_wait = None  # back to the review queue
    audit.write(
        session,
        actor_id=actor.id,
        action="confirmation.reply",
        entity="instrument",
        entity_id=inst.id,
        old={"confirmation_status": old},
        new={
            "confirmation_id": row.id,
            "status": row.status,
            "reply_domain": domain,
            "official_domain": contact.official_domain if contact else None,
            "confirmation_status": inst.confirmation_status,
        },
    )
    session.commit()
    return row
