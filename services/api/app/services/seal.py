"""Stage 9a: seal check. QR token -> fetch sealed certificate -> verify Ed25519 against the
trusted key directory -> compare sealed fields with the fields read from the document."""

from typing import Any

from sqlalchemy import select

from app import audit
from app.config import get_settings
from app.db import SessionLocal
from app.integrations import simbank
from app.jobs.queue import enqueue
from app.models import Document, FieldExtract, Instrument, SealCheck, TrustedKey
from app.models.enums import ConfirmationStatus, OwnerType, SealResult
from app.pipeline import compare
from app.services.checks import extracted_map, is_evidence
from sealing import BadSignature, SealError, UnknownKey, public_key_from_b64, seal_digest, verify

QR_PREFIX = "FDRSEAL1"
SEALED_FIELDS = {  # sealed certificate path -> field_extract name
    ("fd_number",): "number",
    ("principal",): "principal",
    ("issue_date",): "issue_date",
    ("maturity_date",): "maturity_date",
    ("holder_names",): "holders",
    ("rate",): "rate",
    ("maturity_value",): "maturity_value",
    ("lien", "amount"): "lien_amount",
    ("lien", "beneficiary"): "lien_beneficiary",
}
MUST_READ = {"number", "principal", "issue_date", "maturity_date"}


def parse_token(token: str | None) -> tuple[str, str, str] | None:
    parts = (token or "").split("|")
    if len(parts) != 4 or parts[0] != QR_PREFIX or not all(parts[1:]):
        return None
    return parts[1], parts[2], parts[3]


def compare_sealed(
    cert: dict[str, Any], extracted: dict[str, list[compare.Extracted]]
) -> list[dict[str, Any]]:
    s = get_settings()
    diffs = []
    for path, name in SEALED_FIELDS.items():
        sealed: Any = cert
        for key in path:
            sealed = sealed.get(key) if isinstance(sealed, dict) else None
        if sealed is None:
            continue
        found = extracted.get(name, [])
        if not found:
            if name in MUST_READ:
                diffs.append(
                    {"field": name, "kind": "unreadable", "sealed": sealed, "document": None}
                )
            continue
        ex = found[0]
        outcome, detail = compare.compare_value(
            name, sealed, ex, s.name_match_min, s.name_review_min
        )
        if outcome == "mismatch" or outcome == "unreadable":
            diffs.append(
                {
                    "field": name,
                    "kind": "different",
                    "sealed": sealed,
                    "document": ex.value,
                    **detail,
                }
            )
        elif outcome == "possible_alias":
            diffs.append(
                {
                    "field": name,
                    "kind": "possible_alias",
                    "sealed": sealed,
                    "document": ex.value,
                    **detail,
                }
            )
    return diffs


def _verify(
    token: tuple[str, str, str], keys: dict[str, str], cert: dict[str, Any] | None
) -> tuple[SealResult, list[dict[str, Any]], dict[str, Any] | None]:
    bank_id, cert_id, digest = token
    if not keys:
        return SealResult.UNKNOWN_ISSUER, [{"reason": f"no trusted key for {bank_id}"}], None
    if cert is None:
        return (
            SealResult.SEAL_MISMATCH,
            [{"field": "certificate", "kind": "not_found", "cert_id": cert_id}],
            None,
        )
    try:
        payload = verify(cert, {k: public_key_from_b64(v) for k, v in keys.items()})
    except UnknownKey:
        return SealResult.UNKNOWN_ISSUER, [{"reason": "certificate key is not trusted"}], None
    except (BadSignature, SealError):
        return (
            SealResult.UNKNOWN_ISSUER,
            [{"reason": "certificate signature does not verify"}],
            None,
        )
    if payload.get("bank_id") != bank_id or payload.get("cert_id") != cert_id:
        return SealResult.UNKNOWN_ISSUER, [{"reason": "certificate does not match the QR"}], None
    if seal_digest(cert) != digest:
        return SealResult.SEAL_MISMATCH, [{"field": "qr_digest", "kind": "different"}], payload
    return SealResult.SEAL_VALID, [], payload


def seal_check(document_id: int) -> None:
    with SessionLocal() as session:
        doc = session.get(Document, document_id)
        if doc is None or doc.owner_type != OwnerType.INSTRUMENT:
            return
        if not doc.qr_token and not is_evidence(doc):
            return  # nothing to seal-check on, e.g. an affidavit
        token = parse_token(doc.qr_token)
        fields = list(
            session.scalars(select(FieldExtract).where(FieldExtract.document_id == doc.id))
        )
        extracted = extracted_map([doc], fields)
        keys = {}
        if token:
            keys = {
                k.key_id: k.public_key
                for k in session.scalars(
                    select(TrustedKey).where(
                        TrustedKey.bank_id == token[0], TrustedKey.revoked_at.is_(None)
                    )
                )
            }
        instrument_id = doc.owner_id

    # Network call outside any transaction.
    cert = simbank.fetch_certificate(token[1]) if token and keys else None

    if token is None:
        result, payload = SealResult.UNSEALED, None
        diffs: list[dict[str, Any]] = []
    else:
        result, diffs, payload = _verify(token, keys, cert)
        if result is SealResult.SEAL_VALID and payload is not None:
            diffs = compare_sealed(payload, extracted)
            if any(d["kind"] in ("different", "unreadable") for d in diffs):
                result = SealResult.SEAL_MISMATCH

    with SessionLocal() as session:
        inst = session.get(Instrument, instrument_id)
        if inst is None:
            return
        session.add(
            SealCheck(
                instrument_id=inst.id,
                document_id=document_id,
                cert_id=token[1] if token else None,
                result=result,
                differences_json=diffs,
            )
        )
        old = inst.confirmation_status
        if result is SealResult.SEAL_VALID:
            if old in (ConfirmationStatus.UNCONFIRMED, ConfirmationStatus.DISCREPANCY):
                inst.confirmation_status = ConfirmationStatus.SEAL_VALID
            if payload and not inst.simbank_fd_number:
                inst.simbank_fd_number = str(payload["fd_number"])
        elif result is SealResult.SEAL_MISMATCH:
            inst.confirmation_status = ConfirmationStatus.DISCREPANCY
        enqueue(session, "run_checks", {"instrument_id": inst.id})
        audit.write(
            session,
            actor_id=None,
            action="seal.check",
            entity="instrument",
            entity_id=inst.id,
            old={"confirmation_status": old},
            new={
                "document_id": document_id,
                "result": result,
                "differences": diffs,
                "confirmation_status": inst.confirmation_status,
            },
            rule_version="seal@1",
        )
        session.commit()
