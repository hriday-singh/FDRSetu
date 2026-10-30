"""Release workflow (clause 6.46): request, pre-checks, parallel clearances, NOC or sanction,
second approver, then a signed instruction to SimBank. The system never moves money."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from typing import Any

from pydantic_core import to_jsonable_python
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import SessionLocal, utcnow
from app.deps import PageParams
from app.errors import AppError, forbidden, not_found
from app.integrations import simbank
from app.jobs.queue import enqueue
from app.models import (
    Alert,
    CheckResult,
    Clearance,
    Document,
    Instrument,
    Job,
    OrderRecord,
    ReleaseCase,
    TrustedKey,
    User,
)
from app.models.enums import (
    AlertStatus,
    ClearanceOutcome,
    ConfirmationStatus,
    DecisionStatus,
    LifecycleStatus,
    ReleaseStatus,
    Role,
)
from app.repositories import documents as docs_repo
from app.repositories import release as repo
from app.rules.loader import RuleView, views
from app.services.records import get_instrument
from sealing import (
    Ed25519PrivateKey,
    SealError,
    canonical,
    load_or_create_private_key,
    public_key_from_b64,
    public_key_to_b64,
    sign,
    verify,
)

INSTRUCTION_LIFETIME = timedelta(minutes=15)
ORDER_ROLE = {"noc": Role.APPROVAL_BUREAU, "sanction": Role.COUNCIL}


@dataclass(frozen=True)
class CaseView:
    case: ReleaseCase
    instrument: Instrument
    clearances: list[Clearance]
    orders: list[OrderRecord]
    documents: list[Document]
    required_units: list[str]
    order_type: str


def _rule(session: Session) -> RuleView:
    return views(session)["release_6_46"]


def required_units(rule: RuleView, case: ReleaseCase) -> list[str]:
    units = list(rule.params["clearance_units"])
    if case.embezzlement_matter:
        units.append(rule.params["embezzlement_extra_unit"])
    return units


def _load(session: Session, actor: User, case_id: int) -> tuple[ReleaseCase, Instrument]:
    case = repo.get(session, actor, case_id)
    if case is None:
        raise not_found("Release case")
    inst = session.get(Instrument, case.instrument_id)
    assert inst is not None
    return case, inst


def _need(case: ReleaseCase, *statuses: ReleaseStatus, message: str) -> None:
    if case.status not in statuses:
        raise AppError("RELEASE_BLOCKED", message, 409, {"status": case.status})


def _audit(session: Session, actor: User | None, case: ReleaseCase, action: str, **kw: Any) -> None:
    audit.write(
        session,
        actor_id=actor.id if actor else None,
        action=f"release.{action}",
        entity="release_case",
        entity_id=case.id,
        rule_version="release_6_46@1",
        **kw,
    )


def view(session: Session, actor: User, case_id: int) -> CaseView:
    case, inst = _load(session, actor, case_id)
    rule = _rule(session)
    return CaseView(
        case,
        inst,
        repo.clearances(session, case.id),
        repo.orders(session, case.id),
        repo.documents(session, case.id),
        required_units(rule, case),
        rule.params["order_type_by_route"][inst.route],
    )


def listing(
    session: Session, actor: User, page: PageParams, status: str | None
) -> tuple[list[ReleaseCase], int]:
    return repo.listing(session, actor, page, status)


# ---------- 1. request ----------


def create(
    session: Session,
    actor: User,
    instrument_id: int,
    reason: str | None,
    embezzlement_matter: bool,
    declarations: dict[str, bool],
) -> ReleaseCase:
    inst = get_instrument(session, actor, instrument_id)
    if inst.decision_status != DecisionStatus.ACCEPTED:
        raise AppError("RELEASE_BLOCKED", "Only an accepted instrument can be released", 409)
    if repo.open_case(session, inst.id, ReleaseStatus.CLOSED) is not None:
        raise AppError("CONFLICT", "A release case is already open for this instrument", 409)
    known = set(_rule(session).params["declarations"])
    if unknown := set(declarations) - known:
        raise AppError(
            "VALIDATION_ERROR", "Unknown declarations", 422, {"unknown": sorted(unknown)}
        )
    case = ReleaseCase(
        instrument_id=inst.id,
        status=ReleaseStatus.REQUESTED,
        reason=reason,
        embezzlement_matter=embezzlement_matter,
        declarations=declarations,
        requested_by=actor.id,
    )
    session.add(case)
    old = inst.lifecycle_status
    inst.lifecycle_status = LifecycleStatus.RELEASE_REQUESTED
    session.flush()
    _audit(
        session,
        actor,
        case,
        "request",
        old={"lifecycle_status": old},
        new={
            "instrument_id": inst.id,
            "reason": reason,
            "embezzlement_matter": embezzlement_matter,
            "declarations": declarations,
        },
    )
    session.commit()
    return case


# ---------- 2. pre-checks ----------


def _penalty(session: Session, instrument_id: int) -> int:
    """Clause 7.7 penalty preview from the latest amount check, if it found a shortfall."""
    row = session.scalar(
        select(CheckResult)
        .where(
            CheckResult.instrument_id == instrument_id,
            CheckResult.rule_id == "required_deposit",
            CheckResult.outcome == "shortfall",
        )
        .order_by(CheckResult.id.desc())
        .limit(1)
    )
    return int((row.evidence_json or {}).get("penalty_preview") or 0) if row else 0


def precheck_results(
    session: Session, case: ReleaseCase, inst: Instrument, rule: RuleView, today: date
) -> list[dict[str, Any]]:
    kinds: set[str] = set()
    for d in [*repo.documents(session, case.id), *docs_repo.for_instrument(session, inst.id)]:
        kinds |= {d.kind, d.detected_kind or d.kind}
    matured = inst.maturity_date is None or inst.maturity_date <= today
    missing_docs = [
        group for group, allowed in rule.params["documents"].items() if not kinds & set(allowed)
    ]
    missing_decl = [k for k in rule.params["declarations"] if not case.declarations.get(k)]
    penalty = _penalty(session, inst.id)
    balance = inst.principal - penalty
    return [
        {
            "id": "matured_or_reason",
            "ok": matured or bool(case.reason and case.reason.strip()),
            "message": "Matured" if matured else "Premature: a reason is required",
            "evidence": {
                "maturity_date": inst.maturity_date,
                "today": today,
                "reason": case.reason,
            },
        },
        {
            "id": "documents_complete",
            "ok": not missing_docs,
            "message": "All documents present"
            if not missing_docs
            else "Missing: " + ", ".join(m.replace("_", " ") for m in missing_docs),
            "evidence": {"missing": missing_docs},
        },
        {
            "id": "affidavit_6_declarations",
            "ok": not missing_decl,
            "message": "All declarations made"
            if not missing_decl
            else "Declarations missing: " + ", ".join(missing_decl),
            "evidence": {"missing": missing_decl, "note": rule.params["declarations_note"]},
        },
        {
            "id": "instrument_matches_record",
            "ok": inst.decision_status == DecisionStatus.ACCEPTED
            and inst.confirmation_status != ConfirmationStatus.DISCREPANCY,
            "message": "Instrument accepted and no open discrepancy"
            if inst.confirmation_status != ConfirmationStatus.DISCREPANCY
            else "The instrument has an open bank discrepancy",
            "evidence": {"confirmation_status": inst.confirmation_status},
        },
        {
            "id": "balance_and_penalty",
            "ok": balance >= 0,
            "message": f"Balance {balance} paise = principal {inst.principal} - penalty {penalty}",
            "evidence": {"principal": inst.principal, "penalty": penalty, "balance": balance},
        },
    ]


def run_prechecks(session: Session, actor: User, case_id: int) -> ReleaseCase:
    case, inst = _load(session, actor, case_id)
    _need(
        case,
        ReleaseStatus.REQUESTED,
        ReleaseStatus.BLOCKED,
        message="Pre-checks run only before clearances start",
    )
    results = to_jsonable_python(
        precheck_results(session, case, inst, _rule(session), utcnow().date())
    )
    case.precheck_json = results
    case.prepared_by = actor.id
    ev = {r["id"]: r["evidence"] for r in results if r["id"] == "balance_and_penalty"}
    case.penalty_amount = ev["balance_and_penalty"]["penalty"]
    case.balance_amount = ev["balance_and_penalty"]["balance"]
    ok = all(r["ok"] for r in results)
    case.status = ReleaseStatus.AWAITING_CLEARANCES if ok else ReleaseStatus.BLOCKED
    _audit(session, actor, case, "prechecks", new={"status": case.status, "results": results})
    session.commit()
    return case


# ---------- 3. parallel clearances ----------


def record_clearance(
    session: Session,
    actor: User,
    case_id: int,
    unit: str,
    outcome: ClearanceOutcome,
    remarks: str | None,
    evidence_document_id: int | None,
) -> Clearance:
    case, inst = _load(session, actor, case_id)
    _need(
        case,
        ReleaseStatus.AWAITING_CLEARANCES,
        message="Clearances open after the pre-checks pass and close once all are recorded",
    )
    rule = _rule(session)
    units = required_units(rule, case)
    if unit not in units:
        raise AppError("VALIDATION_ERROR", f"{unit} is not a required clearance here", 422)
    if unit == rule.params["embezzlement_extra_unit"]:
        # External NOC for an embezzlement matter: the scrutiny officer uploads it.
        if actor.role != Role.SCRUTINY:
            raise forbidden("The external NOC is recorded by the scrutiny officer")
        doc = session.get(Document, evidence_document_id) if evidence_document_id else None
        if doc is None or doc.owner_type != "release_case" or doc.owner_id != case.id:
            raise AppError("VALIDATION_ERROR", "Upload the external NOC to this case first", 422)
    elif actor.role != Role.CLEARANCE or actor.unit != unit:
        raise forbidden(f"Only the {unit} desk can record this clearance")

    row = session.scalar(
        select(Clearance).where(Clearance.release_case_id == case.id, Clearance.unit == unit)
    )
    old = {"outcome": row.outcome, "signed_by": row.signed_by} if row else None
    if row is None:
        row = Clearance(release_case_id=case.id, unit=unit, signed_by=actor.id, outcome=outcome)
        session.add(row)
    row.outcome, row.remarks, row.evidence_document_id = outcome, remarks, evidence_document_id
    row.signed_by, row.signed_at = actor.id, utcnow()
    session.flush()
    cleared = {
        c.unit for c in repo.clearances(session, case.id) if c.outcome == ClearanceOutcome.CLEARED
    }
    if cleared >= set(units):
        case.status = ReleaseStatus.AWAITING_ORDER
        inst.lifecycle_status = LifecycleStatus.CLEARED
    _audit(
        session,
        actor,
        case,
        "clearance",
        old=old,
        new={"unit": unit, "outcome": outcome, "remarks": remarks, "status": case.status},
    )
    session.commit()
    return row


# ---------- 4. NOC or sanction ----------


def record_order(
    session: Session,
    actor: User,
    case_id: int,
    order_type: str,
    reference: str,
    order_date: date,
    document_id: int | None,
) -> OrderRecord:
    case, inst = _load(session, actor, case_id)
    _need(
        case,
        ReleaseStatus.AWAITING_ORDER,
        message="The NOC or sanction step opens only after every clearance is recorded",
    )
    expected = _rule(session).params["order_type_by_route"][inst.route]
    if order_type != expected:
        raise AppError("VALIDATION_ERROR", f"This route needs a {expected} record", 422)
    if actor.role != ORDER_ROLE[order_type]:
        raise forbidden(f"A {order_type} is recorded by the {ORDER_ROLE[order_type]} desk")
    row = OrderRecord(
        release_case_id=case.id,
        type=order_type,
        reference=reference,
        date=order_date,
        document_id=document_id,
    )
    session.add(row)
    case.status = ReleaseStatus.AWAITING_APPROVAL
    session.flush()
    _audit(
        session,
        actor,
        case,
        "order",
        new={"type": order_type, "reference": reference, "date": order_date},
    )
    session.commit()
    return row


# ---------- 5. second approver ----------


def approve(session: Session, actor: User, case_id: int, reason: str) -> ReleaseCase:
    case, inst = _load(session, actor, case_id)
    _need(case, ReleaseStatus.AWAITING_APPROVAL, message="Nothing is waiting for approval")
    if actor.id in (case.prepared_by, case.requested_by):
        raise AppError("MAKER_CHECKER", "A different person from the preparer must approve", 409)
    case.approved_by, case.approved_at = actor.id, utcnow()
    if inst.simbank_fd_number:
        case.status = ReleaseStatus.APPROVED  # next: signed instruction to SimBank
    else:
        # Manual or legacy case: closes once the order record is stored and approved.
        _close(case, inst)
    _audit(session, actor, case, "approve", new={"status": case.status}, reason=reason)
    session.commit()
    return case


def _close(case: ReleaseCase, inst: Instrument) -> None:
    case.status, case.closed_at = ReleaseStatus.CLOSED, utcnow()
    inst.lifecycle_status = LifecycleStatus.RELEASED


# ---------- 6. signed instruction ----------


@lru_cache(maxsize=1)
def _signing_key() -> Ed25519PrivateKey:
    path = get_settings().aicte_signing_key_file
    if path is None:
        raise AppError("SIGNING_KEY_MISSING", "AICTE_SIGNING_KEY_FILE is not configured", 503)
    return load_or_create_private_key(path)


def public_key() -> dict[str, str]:
    return {
        "key_id": get_settings().aicte_key_id,
        "algorithm": "Ed25519",
        "public_key": public_key_to_b64(_signing_key().public_key()),
    }


def clearance_bundle(session: Session, case: ReleaseCase, inst: Instrument) -> dict[str, Any]:
    """Everything the release rests on, in canonical form. Its SHA-256 goes in the instruction."""
    return {
        "release_case_id": case.id,
        "instrument_id": inst.id,
        "fd_number": inst.simbank_fd_number,
        "prechecks": [{"id": r["id"], "ok": r["ok"]} for r in case.precheck_json],
        "clearances": [
            {
                "unit": c.unit,
                "outcome": c.outcome,
                "signed_by": c.signed_by,
                "signed_at": c.signed_at.isoformat(),
            }
            for c in repo.clearances(session, case.id)
        ],
        "orders": [
            {"type": o.type, "reference": o.reference, "date": o.date.isoformat()}
            for o in repo.orders(session, case.id)
        ],
        "prepared_by": case.prepared_by,
        "approved_by": case.approved_by,
        "penalty": case.penalty_amount,
        "balance": case.balance_amount,
    }


def send(session: Session, actor: User, case_id: int) -> Job:
    case, inst = _load(session, actor, case_id)
    _need(
        case,
        ReleaseStatus.APPROVED,
        ReleaseStatus.REFUSED,
        message="Only an approved case can be sent to the bank",
    )
    if not inst.simbank_fd_number:
        raise AppError("NOT_SIMULATED", "Only SimBank deposits take a signed instruction", 409)
    _signing_key()  # fail now, not in the worker, if the key is not configured
    case.status = ReleaseStatus.SENDING
    job = enqueue(session, "send_release", {"release_case_id": case.id})
    _audit(session, actor, case, "send", new={"job_id": job.id})
    session.commit()
    return job


def _bank_keys(session: Session) -> dict[str, Any]:
    return {
        k.key_id: public_key_from_b64(k.public_key)
        for k in session.scalars(
            select(TrustedKey).where(
                TrustedKey.bank_id == get_settings().simbank_bank_id,
                TrustedKey.revoked_at.is_(None),
            )
        )
    }


def _verified_reply(
    reply: dict[str, Any], keys: dict[str, Any], ins: dict[str, Any]
) -> dict[str, Any]:
    """The bank's reply counts only if its signature verifies and it answers this instruction."""
    try:
        payload = verify(reply, keys)
    except SealError:
        return {"status": "refused", "reason": "bank reply signature does not verify"}
    if payload.get("instruction_id") != ins["instruction_id"]:
        return {"status": "refused", "reason": "bank reply is for another instruction"}
    return payload


def send_release(case_id: int) -> None:
    """Worker: build and sign the instruction, send it, verify the signed reply."""
    s = get_settings()
    with SessionLocal() as session:
        case = session.get(ReleaseCase, case_id)
        if case is None or case.status != ReleaseStatus.SENDING:
            return
        inst = session.get(Instrument, case.instrument_id)
        assert inst is not None and inst.simbank_fd_number
        bundle = clearance_bundle(session, case, inst)
        now = utcnow()
        ins = sign(
            {
                "instruction_id": uuid.uuid4().hex,
                "bank_id": s.simbank_bank_id,
                "fd_number": inst.simbank_fd_number,
                "action": "RELEASE_LIEN",
                "amount": inst.lien_amount if inst.lien_amount is not None else inst.principal,
                "clearance_hash": hashlib.sha256(canonical(bundle)).hexdigest(),
                "maker": f"user:{case.prepared_by}",
                "checker": f"user:{case.approved_by}",
                "issued_at": now.isoformat(),
                "expires_at": (now + INSTRUCTION_LIFETIME).isoformat(),
                "nonce": secrets.token_hex(16),
            },
            _signing_key(),
            s.aicte_key_id,
        )
        case.instruction_id, case.instruction_json = ins["instruction_id"], ins
        case.clearance_hash = ins["clearance_hash"]
        keys = _bank_keys(session)
        session.commit()  # the signed instruction is on record before it leaves

    reply = simbank.post_release(ins)  # network; a transport error retries the job

    with SessionLocal() as session:
        case = session.get(ReleaseCase, case_id)
        assert case is not None
        inst = session.get(Instrument, case.instrument_id)
        assert inst is not None
        result = _verified_reply(reply, keys, ins)
        case.ack_json = reply
        case.ack_status = "accepted" if result.get("status") == "accepted" else "refused"
        if case.ack_status == "accepted":
            _close(case, inst)
            case.refusal_reason = None
            for a in session.scalars(select(Alert).where(Alert.instrument_id == inst.id)):
                a.status = AlertStatus.RESOLVED
        else:
            case.status = ReleaseStatus.REFUSED
            case.refusal_reason = str(result.get("reason") or "refused")
        _audit(
            session,
            None,
            case,
            "bank_reply",
            new={
                "instruction_id": ins["instruction_id"],
                "ack_status": case.ack_status,
                "reason": case.refusal_reason,
                "status": case.status,
            },
        )
        session.commit()


def send_failed(case_id: int, error: str) -> None:
    with SessionLocal() as session:
        case = session.get(ReleaseCase, case_id)
        if case is None:
            return
        case.status, case.refusal_reason = ReleaseStatus.REFUSED, f"not delivered: {error[:500]}"
        _audit(session, None, case, "send_failed", new={"error": case.refusal_reason})
        session.commit()


def replay(session: Session, actor: User, case_id: int) -> dict[str, Any]:
    """Demo: send the stored instruction again. SimBank must refuse it; nothing here changes."""
    case, _ = _load(session, actor, case_id)
    if not case.instruction_json:
        raise AppError("RELEASE_BLOCKED", "No instruction has been sent for this case", 409)
    reply = simbank.post_release(case.instruction_json)
    result = _verified_reply(reply, _bank_keys(session), case.instruction_json)
    _audit(session, actor, case, "replay", new={"reply": result})
    session.commit()
    return result
