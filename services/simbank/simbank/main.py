from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal, Self
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from sealing import public_key_to_b64
from simbank import bank, letter
from simbank.config import BANNER, get_settings
from simbank.db import FD, get_session

DbSession = Annotated[Session, Depends(get_session)]

app = FastAPI(title=f"SimBank ({BANNER})", version="0.1.0", description=BANNER)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
templates.env.globals["banner"] = BANNER


@app.middleware("http")
async def banner(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    response = await call_next(request)
    response.headers["X-Simulated-Bank"] = BANNER
    return response


class FDIn(BaseModel):
    holder_names: list[str] = Field(min_length=1, max_length=5)
    principal: int = Field(gt=0, description="paise")
    rate: str = Field(pattern=r"^\d{1,2}\.\d{2}$")
    issue_date: date
    maturity_date: date
    branch: str = Field(default="Demo Branch", max_length=200)
    lien_beneficiary: str = Field(default="AICTE", max_length=200)
    lien_amount: int | None = Field(default=None, ge=0, description="paise, default principal")
    payout: str = Field(default="cumulative", max_length=32)
    maturity_value: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def dates(self) -> Self:
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity date must be after issue date")
        return self


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "notice": BANNER}


@app.get("/public-key")
def public_key() -> dict[str, str]:
    s = get_settings()
    return {
        "bank_id": s.bank_id,
        "key_id": s.key_id,
        "algorithm": "Ed25519",
        "public_key": public_key_to_b64(bank.private_key().public_key()),
        "notice": BANNER,
    }


@app.post("/fd", status_code=201)
def create_fd(body: FDIn, session: DbSession) -> dict[str, Any]:
    # ponytail: no auth on the simulator; it runs on localhost for the demo only
    fd, cert = bank.create_fd(
        session,
        holder_names=body.holder_names,
        principal=body.principal,
        rate=body.rate,
        issue_date=body.issue_date,
        maturity_date=body.maturity_date,
        branch=body.branch,
        lien_beneficiary=body.lien_beneficiary,
        lien_amount=body.lien_amount,
        payout=body.payout,
        maturity_value_paise=body.maturity_value,
    )
    return {
        "certificate": cert.payload_json,
        "qr_token": bank.token_for(cert),
        "pdf_url": f"/certificate/{cert.cert_id}/pdf",
        "ifsc": fd.ifsc,
        "notice": BANNER,
    }


@app.get("/certificate/{cert_id}")
def get_certificate(cert_id: str, session: DbSession) -> dict[str, Any]:
    cert = bank.certificate(session, cert_id)
    if cert is None:
        raise HTTPException(404, "certificate not found")
    return cert.payload_json


@app.get("/certificate/{cert_id}/pdf")
def get_certificate_pdf(cert_id: str, session: DbSession) -> Response:
    cert = bank.certificate(session, cert_id)
    if cert is None:
        raise HTTPException(404, "certificate not found")
    return Response(bank.certificate_pdf(session, cert), media_type="application/pdf")


@app.get("/fd/{fd_number}/status")
def fd_status(fd_number: str, session: DbSession) -> dict[str, Any]:
    fd = bank.fd_by_number(session, fd_number)
    if fd is None:
        raise HTTPException(404, "fd not found")
    return bank.status(fd)


def _fd(session: Session, fd_number: str) -> FD:
    fd = bank.fd_by_number(session, fd_number)
    if fd is None:
        raise HTTPException(404, "fd not found")
    return fd


class KeyIn(BaseModel):
    key_id: str = Field(min_length=1, max_length=64)
    owner: str = Field(default="AICTE", min_length=1, max_length=64)
    public_key: str = Field(min_length=40, max_length=128)


@app.post("/admin/keys", status_code=201)
def register_key(body: KeyIn, session: DbSession) -> dict[str, str]:
    # ponytail: unauthenticated like the rest of the simulator; localhost demo only
    try:
        row = bank.register_key(session, body.key_id, body.owner, body.public_key)
    except ValueError as exc:
        raise HTTPException(422, "public_key must be a base64 raw Ed25519 key") from exc
    return {"key_id": row.key_id, "owner": row.owner, "notice": BANNER}


@app.post("/release")
def release(body: dict[str, Any], session: DbSession) -> JSONResponse:
    """Signed acknowledgement (200) or signed refusal with the reason (409)."""
    accepted, reply = bank.release(session, body)
    return JSONResponse(reply, status_code=200 if accepted else 409)


class DemoEventIn(BaseModel):
    fd_number: str = Field(min_length=1, max_length=32)
    event: bank.DemoEvent


@app.post("/demo/event")
def demo_event(body: DemoEventIn, session: DbSession) -> dict[str, Any]:
    fd = _fd(session, body.fd_number)
    refusal = bank.demo_event(session, fd, body.event)
    if refusal:
        raise HTTPException(409, refusal)
    return bank.status(fd)


@app.get("/letter/{fd_number}")
def bank_letter(
    fd_number: str,
    session: DbSession,
    quality: Literal["good", "weak", "conditional", "contradictory"] = "good",
) -> Response:
    pdf = letter.render(_fd(session, fd_number), quality)
    return Response(pdf, media_type="application/pdf")


# ---------- admin pages (server-rendered, no frontend build) ----------


@app.get("/admin", response_class=HTMLResponse)
def admin_home(request: Request, session: DbSession) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "admin.html",
        {"fds": bank.list_fds(session), "instructions": bank.instructions(session)},
    )


@app.get("/admin/fd/{fd_number}", response_class=HTMLResponse)
def admin_fd(request: Request, fd_number: str, session: DbSession) -> HTMLResponse:
    fd = _fd(session, fd_number)
    return templates.TemplateResponse(
        request,
        "fd.html",
        {
            "fd": fd,
            "events": bank.events(session, fd),
            "instructions": bank.instructions(session, fd.fd_number),
            "message": request.query_params.get("message"),
        },
    )


@app.post("/admin/fd/{fd_number}/event")
def admin_event(
    request: Request,
    fd_number: str,
    event: Annotated[bank.DemoEvent, Form()],
    session: DbSession,
) -> RedirectResponse:
    refusal = bank.demo_event(session, _fd(session, fd_number), event)
    message = f"Refused: {refusal}" if refusal else f"Applied: {event}"
    root = request.scope.get("root_path", "")  # "/simbank" when mounted inside the API
    return RedirectResponse(
        f"{root}/admin/fd/{fd_number}?{urlencode({'message': message})}", status_code=303
    )
