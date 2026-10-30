from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel

from app.deps import DbSession, require_role
from app.models import User
from app.models.enums import Role
from app.schemas import Schema
from app.services import lab, reports

router = APIRouter(tags=["reports"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
LabRunner = Annotated[User, Depends(require_role(Role.ADMIN))]
LabReader = Annotated[User, Depends(require_role(Role.ADMIN, Role.AUDITOR, Role.APPROVER))]


@router.get("/reports/{name}")
def report(
    name: str,
    session: DbSession,
    user: AnyUser,
    format: Annotated[Literal["csv", "pdf"], Query()] = "csv",
) -> Response:
    title, cols, rows = reports.build(session, user, name)
    if format == "pdf":
        body, media = reports.to_pdf(title, cols, rows), "application/pdf"
    else:
        body, media = reports.to_csv(cols, rows), "text/csv; charset=utf-8"
    return Response(
        body,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{name}.{format}"'},
    )


class LabRunOut(Schema):
    id: int
    status: str
    started_by: int
    created_at: datetime
    finished_at: datetime | None
    error: str | None
    suites_json: list[dict[str, Any]]


class LabResultsOut(BaseModel):
    run: LabRunOut
    passed: int
    total: int
    notice: str


@router.post("/lab/run", status_code=202)
def lab_run(session: DbSession, user: LabRunner) -> LabRunOut:
    return LabRunOut.model_validate(lab.start(session, user))


@router.get("/lab/results")
def lab_results(
    session: DbSession, user: LabReader, run_id: Annotated[int | None, Query()] = None
) -> LabResultsOut:
    run = lab.latest(session, run_id)
    return LabResultsOut(
        run=LabRunOut.model_validate(run),
        passed=sum(g["passed"] for g in run.suites_json),
        total=sum(g["total"] for g in run.suites_json),
        notice=lab.NOTICE,
    )
