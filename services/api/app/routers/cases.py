from typing import Annotated

from fastapi import APIRouter, Depends

from app.deps import DbSession, Paging, require_role
from app.models import User
from app.models.enums import STAFF_ROLES, Role
from app.schemas import Page
from app.schemas.documents import (
    CaseOut,
    CheckResultOut,
    CorrectionIn,
    DocumentOut,
    FieldExtractOut,
    JobsQueuedOut,
    SealCheckOut,
)
from app.schemas.records import InstrumentOut
from app.schemas.review import (
    AlertOut,
    ApproveIn,
    AuditOut,
    ConfirmationOut,
    DecisionIn,
    DecisionOut,
    LetterResultOut,
    NoteIn,
    NoteOut,
)
from app.services import cases as service
from app.services import review

router = APIRouter(tags=["cases"])

Staff = Annotated[User, Depends(require_role(*STAFF_ROLES))]
Maker = Annotated[User, Depends(require_role(Role.SCRUTINY))]
Checker = Annotated[User, Depends(require_role(Role.APPROVER))]
Reviewer = Annotated[User, Depends(require_role(Role.SCRUTINY, Role.APPROVER))]


@router.get("/cases/{instrument_id}")
def get_case(instrument_id: int, session: DbSession, user: Staff) -> CaseOut:
    c = service.get_case(session, user, instrument_id)
    return CaseOut(
        instrument=InstrumentOut.model_validate(c.instrument),
        documents=[DocumentOut.model_validate(d) for d in c.documents],
        fields=[FieldExtractOut.model_validate(f) for f in c.fields],
        checks=[CheckResultOut.model_validate(r) for r in c.checks],
        seal_checks=[SealCheckOut.model_validate(s) for s in c.seal_checks],
        letter_results=[LetterResultOut.model_validate(r) for r in c.letter_results],
        notes=[NoteOut.model_validate(n) for n in c.notes],
        decisions=[DecisionOut.model_validate(d) for d in c.decisions],
        confirmations=[ConfirmationOut.model_validate(b) for b in c.confirmations],
        alerts=[AlertOut.model_validate(a) for a in c.alerts],
    )


@router.get("/cases/{instrument_id}/timeline")
def timeline(instrument_id: int, session: DbSession, user: Staff, page: Paging) -> Page[AuditOut]:
    items, total = service.timeline(session, user, instrument_id, page)
    return Page(
        items=[AuditOut.model_validate(a) for a in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/cases/{instrument_id}/notes", status_code=201)
def add_note(instrument_id: int, body: NoteIn, session: DbSession, user: Reviewer) -> NoteOut:
    return NoteOut.model_validate(
        review.add_note(session, user, instrument_id, body.kind, body.body)
    )


@router.post("/cases/{instrument_id}/decision", status_code=201)
def decide(instrument_id: int, body: DecisionIn, session: DbSession, user: Maker) -> DecisionOut:
    row = review.decide(session, user, instrument_id, body.decision, body.reason)
    return DecisionOut.model_validate(row)


@router.post("/cases/{instrument_id}/approve")
def approve(instrument_id: int, body: ApproveIn, session: DbSession, user: Checker) -> DecisionOut:
    row = review.approve(session, user, instrument_id, body.approve, body.reason, body.decision)
    return DecisionOut.model_validate(row)


@router.get("/queues/{name}")
def queue(name: str, session: DbSession, user: Staff, page: Paging) -> Page[InstrumentOut]:
    items, total = service.queue(session, user, name, page)
    return Page(
        items=[InstrumentOut.model_validate(i) for i in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/cases/{instrument_id}/fields/{field_name}/correct")
def correct_field(
    instrument_id: int, field_name: str, body: CorrectionIn, session: DbSession, user: Maker
) -> FieldExtractOut:
    row = service.correct_field(
        session, user, instrument_id, field_name, body.document_id, body.value, body.reason
    )
    return FieldExtractOut.model_validate(row)


@router.post("/cases/{instrument_id}/checks", status_code=202)
def rerun_checks(instrument_id: int, session: DbSession, user: Maker) -> JobsQueuedOut:
    return JobsQueuedOut(job_ids=[service.rerun_checks(session, user, instrument_id).id])


@router.post("/instruments/{instrument_id}/seal-check", status_code=202)
def seal_check(instrument_id: int, session: DbSession, user: Maker) -> JobsQueuedOut:
    jobs = service.requeue_seal_checks(session, user, instrument_id)
    return JobsQueuedOut(job_ids=[j.id for j in jobs])
