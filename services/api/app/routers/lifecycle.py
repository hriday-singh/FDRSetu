from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.deps import DbSession, Paging, require_role
from app.models import User
from app.models.enums import AlertStatus, Role, Severity
from app.schemas import Page
from app.schemas.admin import ReasonIn
from app.schemas.documents import JobsQueuedOut
from app.schemas.review import (
    AlertOut,
    ConfirmationOut,
    ConfirmationReplyIn,
    ConfirmationRequestIn,
)
from app.services import confirmation
from app.services import lifecycle as service

router = APIRouter(tags=["lifecycle"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
AckUser = Annotated[
    User, Depends(require_role(Role.INSTITUTION, Role.SCRUTINY, Role.APPROVER, Role.ADMIN))
]
Maker = Annotated[User, Depends(require_role(Role.SCRUTINY))]


@router.get("/alerts")
def list_alerts(
    session: DbSession,
    user: AnyUser,
    page: Paging,
    status: Annotated[AlertStatus | None, Query()] = None,
    severity: Annotated[Severity | None, Query()] = None,
    kind: Annotated[str | None, Query(max_length=64)] = None,
) -> Page[AlertOut]:
    items, total = service.list_alerts(session, user, page, status, severity, kind)
    return Page(
        items=[AlertOut.model_validate(a) for a in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/alerts/{alert_id}/ack")
def ack_alert(alert_id: int, body: ReasonIn, session: DbSession, user: AckUser) -> AlertOut:
    return AlertOut.model_validate(service.ack_alert(session, user, alert_id, body.reason))


@router.get("/dashboard/counts")
def dashboard_counts(session: DbSession, user: AnyUser) -> dict[str, int]:
    return service.dashboard_counts(session, user)


@router.post("/instruments/{instrument_id}/bank-status", status_code=202)
def bank_status(instrument_id: int, session: DbSession, user: Maker) -> JobsQueuedOut:
    return JobsQueuedOut(job_ids=[service.request_bank_status(session, user, instrument_id).id])


def _pdf(ref: str, confirmation_id: int, data: bytes, status: int = 200) -> Response:
    name = ref.replace("/", "-")
    return Response(
        data,
        media_type="application/pdf",
        status_code=status,
        headers={
            "Content-Disposition": f'attachment; filename="{name}.pdf"',
            "X-Request-Ref": ref,
            "X-Confirmation-Id": str(confirmation_id),
        },
    )


@router.post("/instruments/{instrument_id}/confirmation-request", status_code=201)
def confirmation_request(
    instrument_id: int, body: ConfirmationRequestIn, session: DbSession, user: Maker
) -> Response:
    """Creates the request and returns the letter PDF with its reference number."""
    row, pdf = confirmation.request(session, user, instrument_id, body.contact_id)
    assert row.request_ref is not None
    return _pdf(row.request_ref, row.id, pdf, 201)


@router.get("/confirmations/{confirmation_id}/pdf")
def confirmation_pdf(confirmation_id: int, session: DbSession, user: Maker) -> Response:
    ref, pdf = confirmation.request_pdf(session, user, confirmation_id)
    return _pdf(ref, confirmation_id, pdf)


@router.post("/instruments/{instrument_id}/confirmation-reply")
def confirmation_reply(
    instrument_id: int, body: ConfirmationReplyIn, session: DbSession, user: Maker
) -> ConfirmationOut:
    row = confirmation.reply(session, user, instrument_id, **body.model_dump())
    return ConfirmationOut.model_validate(row)
