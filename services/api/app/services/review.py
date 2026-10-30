"""Reviewer notes and decisions. Every decision needs a reason; high-risk acceptance and any
referral wait for an approving officer who is not the person who decided (maker-checker)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.db import utcnow
from app.errors import AppError, not_found
from app.models import CaseDecision, CaseNote, Instrument, User
from app.models.enums import (
    Decision,
    DecisionState,
    DecisionStatus,
    Priority,
    ProcessingStatus,
    ReviewWait,
    ScreeningStatus,
)
from app.pipeline.lifecycle import status_for
from app.services import settings as app_settings
from app.services.records import get_instrument

HIGH_RISK = {Priority.HIGH, Priority.CRITICAL}
FINAL = {
    Decision.ACCEPT: DecisionStatus.ACCEPTED,
    Decision.RETURN: DecisionStatus.RETURNED,
    Decision.REJECT: DecisionStatus.REJECTED,
}


def add_note(session: Session, actor: User, instrument_id: int, kind: str, body: str) -> CaseNote:
    inst = get_instrument(session, actor, instrument_id)
    note = CaseNote(instrument_id=inst.id, author_id=actor.id, kind=kind, body=body)
    session.add(note)
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action=f"case.{kind}",
        entity="instrument",
        entity_id=inst.id,
        new={"note_id": note.id, "body": body},
    )
    session.commit()
    return note


def _apply(session: Session, inst: Instrument, decision: Decision) -> None:
    """Make a decision take effect on the instrument's status tracks."""
    if decision is Decision.HOLD:
        inst.review_wait = ReviewWait.BANK_REPLY
        return
    inst.review_wait = None
    inst.decision_status = FINAL[decision]
    if decision is Decision.ACCEPT and inst.lifecycle_status is None:
        s = app_settings.load(session)
        inst.lifecycle_status = status_for(
            inst.maturity_date, utcnow().date(), s.expiring_within_days
        )


def decide(
    session: Session, actor: User, instrument_id: int, decision: Decision, reason: str
) -> CaseDecision:
    inst = get_instrument(session, actor, instrument_id)
    if inst.decision_status != DecisionStatus.UNDECIDED:
        raise AppError("CONFLICT", f"Case is already {inst.decision_status}", 409)
    if inst.review_wait == ReviewWait.APPROVAL:
        raise AppError("CONFLICT", "A decision is already waiting for the approving officer", 409)
    if decision is Decision.ACCEPT:
        if inst.processing_status != ProcessingStatus.READY_FOR_REVIEW:
            raise AppError(
                "DECISION_BLOCKED",
                "Extraction is running or fields still need correction",
                409,
                {"processing_status": inst.processing_status},
            )
        if inst.screening_status == ScreeningStatus.PENDING:
            raise AppError("DECISION_BLOCKED", "Checks have not run yet", 409)

    needs_checker = decision is Decision.REFER or (
        decision is Decision.ACCEPT and inst.review_priority in HIGH_RISK
    )
    row = CaseDecision(
        instrument_id=inst.id,
        decision=decision,
        reason=reason,
        priority=inst.review_priority,
        state=DecisionState.AWAITING_APPROVAL if needs_checker else DecisionState.FINAL,
        decided_by=actor.id,
    )
    session.add(row)
    old = {"decision_status": inst.decision_status, "review_wait": inst.review_wait}
    if needs_checker:
        inst.review_wait = ReviewWait.APPROVAL
    else:
        _apply(session, inst, decision)
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action="case.decision",
        entity="instrument",
        entity_id=inst.id,
        old=old,
        new={
            "decision": decision,
            "state": row.state,
            "priority": inst.review_priority,
            "decision_status": inst.decision_status,
            "lifecycle_status": inst.lifecycle_status,
        },
        reason=reason,
    )
    session.commit()
    return row


def approve(
    session: Session,
    actor: User,
    instrument_id: int,
    approve: bool,
    reason: str,
    final_decision: Decision | None,
) -> CaseDecision:
    inst = get_instrument(session, actor, instrument_id)
    row = session.scalar(
        select(CaseDecision)
        .where(
            CaseDecision.instrument_id == inst.id,
            CaseDecision.state == DecisionState.AWAITING_APPROVAL,
        )
        .order_by(CaseDecision.id.desc())
        .limit(1)
    )
    if row is None:
        raise not_found("Decision awaiting approval")
    if row.decided_by == actor.id:
        raise AppError("MAKER_CHECKER", "The approver must be a different person", 409)
    decision = Decision(row.decision)
    if approve and decision is Decision.REFER:
        if final_decision is None or final_decision in (Decision.REFER, Decision.HOLD):
            raise AppError(
                "VALIDATION_ERROR", "A referred case needs accept, return or reject", 422
            )
        decision = final_decision
    row.approved_by, row.approved_at, row.approver_reason = actor.id, utcnow(), reason
    if approve:
        row.state = DecisionState.APPROVED
        _apply(session, inst, decision)
    else:
        row.state = DecisionState.SENT_BACK
        inst.review_wait = None  # back to the review queue
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action="case.approve" if approve else "case.send_back",
        entity="instrument",
        entity_id=inst.id,
        new={
            "decision_id": row.id,
            "decision": decision,
            "decision_status": inst.decision_status,
            "lifecycle_status": inst.lifecycle_status,
        },
        reason=reason,
    )
    session.commit()
    return row
