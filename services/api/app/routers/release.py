from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.deps import DbSession, Paging, require_role
from app.models import User
from app.models.enums import ReleaseStatus, Role
from app.schemas import Page
from app.schemas.admin import ReasonIn
from app.schemas.documents import DocumentOut, JobsQueuedOut
from app.schemas.records import InstrumentOut
from app.schemas.release import (
    ClearanceIn,
    ClearanceOut,
    OrderIn,
    OrderOut,
    ReleaseDetailOut,
    ReleaseIn,
    ReleaseOut,
    ReplayOut,
)
from app.services import release as service

router = APIRouter(tags=["release"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
Requester = Annotated[User, Depends(require_role(Role.INSTITUTION, Role.SCRUTINY))]
Maker = Annotated[User, Depends(require_role(Role.SCRUTINY))]
Clearer = Annotated[User, Depends(require_role(Role.CLEARANCE, Role.SCRUTINY))]
OrderDesk = Annotated[User, Depends(require_role(Role.APPROVAL_BUREAU, Role.COUNCIL))]
Checker = Annotated[User, Depends(require_role(Role.APPROVER))]
Demo = Annotated[User, Depends(require_role(Role.APPROVER, Role.ADMIN))]


@router.get("/public-key", tags=["health"])
def aicte_public_key() -> dict[str, str]:
    """AICTE's release-signing public key, for the bank's trusted key directory."""
    return service.public_key()


@router.post("/release", status_code=201)
def create(body: ReleaseIn, session: DbSession, user: Requester) -> ReleaseOut:
    case = service.create(
        session, user, body.instrument_id, body.reason, body.embezzlement_matter, body.declarations
    )
    return ReleaseOut.model_validate(case)


@router.get("/release")
def listing(
    session: DbSession,
    user: AnyUser,
    page: Paging,
    status: Annotated[ReleaseStatus | None, Query()] = None,
) -> Page[ReleaseOut]:
    items, total = service.listing(session, user, page, status)
    return Page(
        items=[ReleaseOut.model_validate(c) for c in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/release/{case_id}")
def detail(case_id: int, session: DbSession, user: AnyUser) -> ReleaseDetailOut:
    v = service.view(session, user, case_id)
    return ReleaseDetailOut(
        case=ReleaseOut.model_validate(v.case),
        instrument=InstrumentOut.model_validate(v.instrument),
        clearances=[ClearanceOut.model_validate(c) for c in v.clearances],
        orders=[OrderOut.model_validate(o) for o in v.orders],
        documents=[DocumentOut.model_validate(d) for d in v.documents],
        required_units=v.required_units,
        order_type=v.order_type,
        instruction=v.case.instruction_json,
        ack=v.case.ack_json,
    )


@router.post("/release/{case_id}/prechecks")
def prechecks(case_id: int, session: DbSession, user: Maker) -> ReleaseOut:
    return ReleaseOut.model_validate(service.run_prechecks(session, user, case_id))


@router.post("/release/{case_id}/clearances", status_code=201)
def clearance(case_id: int, body: ClearanceIn, session: DbSession, user: Clearer) -> ClearanceOut:
    row = service.record_clearance(
        session, user, case_id, body.unit, body.outcome, body.remarks, body.evidence_document_id
    )
    return ClearanceOut.model_validate(row)


@router.post("/release/{case_id}/order", status_code=201)
def order(case_id: int, body: OrderIn, session: DbSession, user: OrderDesk) -> OrderOut:
    row = service.record_order(
        session, user, case_id, body.type, body.reference, body.date, body.document_id
    )
    return OrderOut.model_validate(row)


@router.post("/release/{case_id}/approve")
def approve(case_id: int, body: ReasonIn, session: DbSession, user: Checker) -> ReleaseOut:
    return ReleaseOut.model_validate(service.approve(session, user, case_id, body.reason))


@router.post("/release/{case_id}/send", status_code=202)
def send(case_id: int, session: DbSession, user: Checker) -> JobsQueuedOut:
    return JobsQueuedOut(job_ids=[service.send(session, user, case_id).id])


@router.post("/release/{case_id}/replay")
def replay(case_id: int, session: DbSession, user: Demo) -> ReplayOut:
    """Demo: resend the stored instruction and show that SimBank refuses it."""
    result = service.replay(session, user, case_id)
    return ReplayOut(status=str(result.get("status")), reason=result.get("reason"))
