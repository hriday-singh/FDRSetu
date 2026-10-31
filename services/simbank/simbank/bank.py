"""SimBank business logic: create FDs with a lien, seal certificates, signed status, signed
release instructions and the demo events that break a lien."""

import re
import secrets
import uuid
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sealing import (
    BadSignature,
    Ed25519PrivateKey,
    SealError,
    UnknownKey,
    load_or_create_private_key,
    public_key_from_b64,
    seal_digest,
    sign,
    verify,
)
from simbank.certificate import maturity_value, qr_token, render_pdf
from simbank.config import BANNER, get_settings
from simbank.db import FD, Certificate, Event, InstructionLog, TrustedKey, UsedNonce, utcnow

CLOCK_SKEW = timedelta(minutes=5)
MAX_LIFETIME = timedelta(minutes=15)
_HASH = re.compile(r"^[0-9a-f]{64}$")

DemoEvent = Literal["close", "take_loan", "remove_lien"]


@lru_cache(maxsize=1)
def private_key() -> Ed25519PrivateKey:
    return load_or_create_private_key(get_settings().key_file)


def _sign(obj: dict[str, Any]) -> dict[str, Any]:
    return sign(obj, private_key(), get_settings().key_id)


def create_fd(
    session: Session,
    *,
    holder_names: list[str],
    principal: int,
    rate: str,
    issue_date: date,
    maturity_date: date,
    branch: str,
    lien_beneficiary: str,
    lien_amount: int | None,
    payout: str,
    maturity_value_paise: int | None,
) -> tuple[FD, Certificate]:
    settings = get_settings()
    fd = FD(
        fd_number=f"SB{secrets.randbelow(10**10):010d}",
        holder_names=holder_names,
        principal=principal,
        rate=rate,
        issue_date=issue_date,
        maturity_date=maturity_date,
        maturity_value=maturity_value_paise
        or maturity_value(principal, rate, issue_date, maturity_date),
        payout=payout,
        branch=branch,
        ifsc=f"{settings.ifsc_prefix}0{secrets.randbelow(10**6):06d}",
        lien_beneficiary=lien_beneficiary,
        lien_amount=principal if lien_amount is None else lien_amount,
    )
    session.add(fd)
    session.flush()
    body = {
        "cert_id": uuid.uuid4().hex,
        "bank_id": settings.bank_id,
        "notice": BANNER,
        "fd_number": fd.fd_number,
        "holder_names": holder_names,
        "principal": fd.principal,
        "rate": fd.rate,
        "issue_date": fd.issue_date.isoformat(),
        "maturity_date": fd.maturity_date.isoformat(),
        "maturity_value": fd.maturity_value,
        "lien": {
            "beneficiary": fd.lien_beneficiary,
            "amount": fd.lien_amount,
            "payable_on_demand": True,
            "no_facility_against": True,
            "no_set_off": True,
            "release_only_on_beneficiary_instruction": True,
            "renewal_and_interest_per_beneficiary": True,
        },
        "issued_at": utcnow().isoformat(),
    }
    cert = Certificate(cert_id=body["cert_id"], fd_id=fd.id, payload_json=_sign(body))
    session.add_all([cert, Event(fd_id=fd.id, kind="created", detail=f"cert {cert.cert_id}")])
    session.commit()
    return fd, cert


def token_for(cert: Certificate) -> str:
    return qr_token(get_settings().bank_id, cert.cert_id, seal_digest(cert.payload_json))


def certificate(session: Session, cert_id: str) -> Certificate | None:
    return session.get(Certificate, cert_id)


def certificate_pdf(session: Session, cert: Certificate) -> bytes:
    fd = session.get(FD, cert.fd_id)
    assert fd is not None
    return render_pdf(cert.payload_json, token_for(cert), fd.branch, fd.ifsc, fd.payout)


def fd_by_number(session: Session, fd_number: str) -> FD | None:
    return session.scalar(select(FD).where(FD.fd_number == fd_number))


def status(fd: FD) -> dict[str, Any]:
    return _sign(
        {
            "bank_id": get_settings().bank_id,
            "notice": BANNER,
            "fd_number": fd.fd_number,
            "active": fd.closed_at is None,
            "closed": fd.closed_at is not None,
            "lien_active": fd.lien_active,
            "lien_amount": fd.lien_amount,
            "facility_taken": fd.facility_taken,
            "as_of": utcnow().isoformat(),
        }
    )


# ---------- trusted beneficiary keys ----------


def register_key(session: Session, key_id: str, owner: str, public_key: str) -> TrustedKey:
    public_key_from_b64(public_key)  # raises ValueError if malformed
    row = session.get(TrustedKey, key_id)
    if row is None:
        row = TrustedKey(key_id=key_id, owner=owner, public_key=public_key)
        session.add(row)
    else:
        row.owner, row.public_key = owner, public_key
    session.commit()
    return row


# ---------- release instructions ----------


class Refused(Exception):
    pass


def _parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise Refused("timestamps missing")
    try:
        at = datetime.fromisoformat(value)
    except ValueError as exc:
        raise Refused("timestamps unreadable") from exc
    if at.tzinfo is None:
        raise Refused("timestamps need a timezone")
    return at


def _check(session: Session, ins: dict[str, Any]) -> tuple[FD, dict[str, Any]]:
    """Every condition from the protocol. Raises Refused with the first one that fails."""
    keys = {
        k.key_id: public_key_from_b64(k.public_key) for k in session.scalars(select(TrustedKey))
    }
    try:
        payload = verify(ins, keys)
    except UnknownKey as exc:
        raise Refused("instruction signed with an unknown key") from exc
    except (BadSignature, SealError) as exc:
        raise Refused("instruction signature does not verify") from exc
    if payload.get("action") != "RELEASE_LIEN":
        raise Refused("unsupported action")
    if payload.get("bank_id") != get_settings().bank_id:
        raise Refused("instruction is for another bank")
    now = utcnow()
    issued, expires = _parse_time(payload.get("issued_at")), _parse_time(payload.get("expires_at"))
    if issued > now + CLOCK_SKEW or expires - issued > MAX_LIFETIME:
        raise Refused("instruction validity window is not acceptable")
    if now > expires:
        raise Refused("instruction has expired")
    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or len(nonce) < 16:
        raise Refused("nonce missing")
    # Recorded before the remaining checks: a correctly signed nonce is spent either way.
    try:
        with session.begin_nested():
            session.add(UsedNonce(nonce=nonce, instruction_id=str(payload.get("instruction_id"))))
    except IntegrityError as exc:
        raise Refused("nonce already used (replay)") from exc
    fd = fd_by_number(session, str(payload.get("fd_number")))
    if fd is None:
        raise Refused("fixed deposit not found")
    if fd.closed_at is not None or not fd.lien_active:
        raise Refused("no active lien on this deposit")
    if payload.get("amount") != fd.lien_amount:
        raise Refused("amount does not match the lien")
    if not isinstance(payload.get("clearance_hash"), str) or not _HASH.match(
        payload["clearance_hash"]
    ):
        raise Refused("clearance hash missing")
    maker, checker = payload.get("maker"), payload.get("checker")
    if not maker or not checker or maker == checker:
        raise Refused("maker and checker must be two different people")
    return fd, payload


def release(session: Session, ins: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Accept or refuse a signed release instruction. The reply is always signed."""
    fd: FD | None = None
    try:
        fd, _ = _check(session, ins)
        accepted, reason = True, None
        fd.lien_active = False
        session.add(Event(fd_id=fd.id, kind="lien_released", detail=str(ins.get("instruction_id"))))
    except Refused as exc:
        accepted, reason = False, str(exc)
    reply = _sign(
        {
            "bank_id": get_settings().bank_id,
            "notice": BANNER,
            "instruction_id": str(ins.get("instruction_id")),
            "fd_number": str(ins.get("fd_number")),
            "status": "accepted" if accepted else "refused",
            "reason": reason,
            "at": utcnow().isoformat(),
        }
    )
    session.add(
        InstructionLog(
            instruction_id=str(ins.get("instruction_id"))[:64],
            fd_number=str(ins.get("fd_number"))[:32],
            status=reply["status"],
            reason=reason,
            payload_json=ins,
            reply_json=reply,
        )
    )
    session.commit()
    return accepted, reply


# ---------- demo events ----------


def demo_event(session: Session, fd: FD, event: DemoEvent) -> str | None:
    """Apply a demo event. Returns a refusal reason, or None when applied."""
    if fd.closed_at is not None:
        return "deposit already closed"
    if event == "close":
        if fd.lien_active:
            # Premature closure is refused while AICTE's lien is active.
            return "lien in favour of the beneficiary is active; a release instruction is needed"
        fd.closed_at = utcnow()
    elif event == "take_loan":
        fd.facility_taken = True
    else:
        fd.lien_active = False
    session.add(Event(fd_id=fd.id, kind=event, detail="demo control"))
    session.commit()
    return None


def list_fds(session: Session, limit: int = 200) -> list[FD]:
    return list(session.scalars(select(FD).order_by(FD.id.desc()).limit(limit)))


def events(session: Session, fd: FD) -> list[Event]:
    return list(session.scalars(select(Event).where(Event.fd_id == fd.id).order_by(Event.id)))


def instructions(session: Session, fd_number: str | None = None) -> list[InstructionLog]:
    stmt = select(InstructionLog).order_by(InstructionLog.id.desc()).limit(200)
    if fd_number:
        stmt = stmt.where(InstructionLog.fd_number == fd_number)
    return list(session.scalars(stmt))
