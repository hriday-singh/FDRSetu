"""Step 10: release request, pre-checks, parallel clearances, NOC, second approver, signed
instruction and acknowledgement. The bank side is checked fully in services/simbank/tests."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.errors import AppError
from app.jobs.worker import drain
from app.models import User
from app.models.enums import Role
from app.services import release as service
from sealing import SealError, public_key_from_b64, sign, verify
from tests import synthetic as syn
from tests.conftest import auth, submit

DECLARATIONS = {
    "no_dues_to_aicte": True,
    "students_not_affected": True,
    "no_pending_complaint": True,
}


class BankRelease:
    """Accepts a correctly signed instruction once; refuses replays. Replies are signed."""

    def __init__(self) -> None:
        self.nonces: set[str] = set()
        self.refuse_with: str | None = None

    def __call__(self, ins: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        key = service.public_key()
        reason = self.refuse_with
        try:
            payload = verify(ins, {key["key_id"]: public_key_from_b64(key["public_key"])})
            if payload["nonce"] in self.nonces:
                reason = "nonce already used (replay)"
            self.nonces.add(payload["nonce"])
            assert payload["maker"] != payload["checker"] and len(payload["clearance_hash"]) == 64
        except SealError:
            reason = "instruction signature does not verify"
        body = {
            "bank_id": "SIMBANK",
            "instruction_id": ins.get("instruction_id"),
            "status": "refused" if reason else "accepted",
            "reason": reason,
        }
        return (409 if reason else 200), sign(body, syn.BANK_KEY, syn.BANK_KEY_ID)


def _accepted(client: TestClient, bank: syn.FakeBank, **over: Any) -> int:
    # The sealed certificate carries the same values as the typed record.
    names = {"number": "fd_number", "issue_date": "issue_date", "maturity_date": "maturity_date"}
    cert = bank.add(syn.certificate(**{names[k]: v for k, v in over.items() if k in names}))
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)), **over)
    r = client.post(
        f"/api/v1/cases/{iid}/decision",
        json={"decision": "accept", "reason": "Checks clear"},
        headers=auth(client, "scrutiny"),
    )
    if r.json()["state"] == "awaiting_approval":  # high-risk: the checker accepts
        r = client.post(
            f"/api/v1/cases/{iid}/approve",
            json={"approve": True, "reason": "Evidence reviewed"},
            headers=auth(client, "approver"),
        )
    assert r.json()["state"] in ("final", "approved"), r.text
    return iid


def _release_docs(client: TestClient, case_id: int) -> None:
    for kind in ("request_letter", "affidavit_6", "loa_eoa"):
        r = client.post(
            "/api/v1/documents",
            headers=auth(client, "inst_user_a"),
            files={"file": (f"{kind}.pdf", syn.text_pdf([f"{kind} for case {case_id}"], kind))},
            data={"owner_type": "release_case", "owner_id": str(case_id), "kind": kind},
        )
        assert r.status_code == 201, r.text
    drain()


def _clear_all(client: TestClient, cid: int) -> None:
    for unit in ("pgrc", "vigilance", "grant_bureau"):
        r = client.post(
            f"/api/v1/release/{cid}/clearances",
            json={"unit": unit, "outcome": "cleared"},
            headers=auth(client, unit),
        )
        assert r.status_code == 201, r.text


@pytest.fixture
def bank_release(bank: syn.FakeBank) -> BankRelease:
    bank.release = BankRelease()
    return bank.release  # type: ignore[no-any-return]


def test_full_release_with_signed_acknowledgement(
    client: TestClient,
    bank: syn.FakeBank,
    bank_release: BankRelease,
    session: Session,
    seed: dict[str, int],
) -> None:
    iid = _accepted(client, bank)
    inst_user, s = auth(client, "inst_user_a"), auth(client, "scrutiny")
    body = {"instrument_id": iid, "embezzlement_matter": False, "declarations": DECLARATIONS}
    r = client.post("/api/v1/release", json=body, headers=inst_user)
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    assert client.post("/api/v1/release", json=body, headers=inst_user).status_code == 409

    blocked = client.post(f"/api/v1/release/{cid}/prechecks", headers=s).json()
    assert blocked["status"] == "blocked"
    failed = {c["id"] for c in blocked["precheck_json"] if not c["ok"]}
    assert failed == {"matured_or_reason", "documents_complete"}  # premature, no documents

    early = client.post(
        f"/api/v1/release/{cid}/order",
        json={"type": "noc", "reference": "NOC/1", "date": "2026-10-31"},
        headers=auth(client, "bureau"),
    )
    assert early.status_code == 409 and early.json()["error"]["code"] == "RELEASE_BLOCKED"

    # Fix the case: a reason for the premature release and the four documents.
    session.expire_all()
    case = service.view(session, session.get(User, seed["scrutiny"]), cid).case  # type: ignore[arg-type]
    case.reason = "Institution closed with AICTE approval"
    session.commit()
    _release_docs(client, cid)
    ok = client.post(f"/api/v1/release/{cid}/prechecks", headers=s).json()
    assert ok["status"] == "awaiting_clearances", ok["precheck_json"]

    wrong_desk = client.post(
        f"/api/v1/release/{cid}/clearances",
        json={"unit": "pgrc", "outcome": "cleared"},
        headers=auth(client, "vigilance"),
    )
    assert wrong_desk.status_code == 403
    _clear_all(client, cid)
    detail = client.get(f"/api/v1/release/{cid}", headers=s).json()
    assert detail["case"]["status"] == "awaiting_order" and detail["order_type"] == "noc"
    assert detail["instrument"]["lifecycle_status"] == "cleared"
    wrong_type = client.post(
        f"/api/v1/release/{cid}/order",
        json={"type": "sanction", "reference": "S/1", "date": "2026-10-31"},
        headers=auth(client, "council"),
    )
    assert wrong_type.status_code == 422
    noc = client.post(
        f"/api/v1/release/{cid}/order",
        json={"type": "noc", "reference": "NOC/2026/17", "date": "2026-10-31"},
        headers=auth(client, "bureau"),
    )
    assert noc.status_code == 201, noc.text

    # The preparer cannot approve, even holding the approver role.
    preparer = session.get(User, seed["scrutiny"])
    assert preparer is not None
    preparer.role = Role.APPROVER
    session.commit()
    session.expire_all()
    with pytest.raises(AppError) as err:
        service.approve(session, preparer, cid, "my own case")
    assert err.value.code == "MAKER_CHECKER"
    preparer.role = Role.SCRUTINY
    session.commit()

    a = auth(client, "approver")
    approved = client.post(
        f"/api/v1/release/{cid}/approve", json={"reason": "Evidence reviewed"}, headers=a
    )
    assert approved.json().get("status") == "approved", approved.text
    assert client.post(f"/api/v1/release/{cid}/send", headers=a).status_code == 202
    drain()
    detail = client.get(f"/api/v1/release/{cid}", headers=s).json()
    assert detail["case"]["status"] == "closed" and detail["case"]["ack_status"] == "accepted"
    assert detail["instrument"]["lifecycle_status"] == "released"
    ins = detail["instruction"]
    assert (
        ins["action"] == "RELEASE_LIEN"
        and ins["clearance_hash"] == detail["case"]["clearance_hash"]
    )
    assert ins["maker"] != ins["checker"]

    replay = client.post(f"/api/v1/release/{cid}/replay", headers=a).json()
    assert replay == {"status": "refused", "reason": "nonce already used (replay)"}


def test_refusal_keeps_case_open_and_manual_case_closes_on_approval(
    client: TestClient, bank: syn.FakeBank, bank_release: BankRelease, session: Session
) -> None:
    iid = _accepted(client, bank, issue_date="2014-07-01", maturity_date="2024-07-01")
    s, a = auth(client, "scrutiny"), auth(client, "approver")
    cid = client.post(
        "/api/v1/release",
        json={"instrument_id": iid, "embezzlement_matter": True, "declarations": DECLARATIONS},
        headers=auth(client, "inst_user_a"),
    ).json()["id"]
    _release_docs(client, cid)
    assert client.post(f"/api/v1/release/{cid}/prechecks", headers=s).json()["status"] == (
        "awaiting_clearances"
    )
    _clear_all(client, cid)
    # Embezzlement matter: the external NOC must be uploaded before it can be recorded.
    missing = client.post(
        f"/api/v1/release/{cid}/clearances",
        json={"unit": "external_noc", "outcome": "cleared"},
        headers=s,
    )
    assert missing.status_code == 422
    noc_doc = client.post(
        "/api/v1/documents",
        headers=s,
        files={"file": ("noc.pdf", syn.text_pdf(["External NOC"], "NOC"))},
        data={"owner_type": "release_case", "owner_id": str(cid), "kind": "other"},
    ).json()["document"]["id"]
    r = client.post(
        f"/api/v1/release/{cid}/clearances",
        json={"unit": "external_noc", "outcome": "cleared", "evidence_document_id": noc_doc},
        headers=s,
    )
    assert r.status_code == 201, r.text
    client.post(
        f"/api/v1/release/{cid}/order",
        json={"type": "noc", "reference": "NOC/9", "date": "2026-10-31"},
        headers=auth(client, "bureau"),
    )
    client.post(f"/api/v1/release/{cid}/approve", json={"reason": "Evidence reviewed"}, headers=a)

    bank_release.refuse_with = "no active lien on this deposit"
    client.post(f"/api/v1/release/{cid}/send", headers=a)
    drain()
    case = client.get(f"/api/v1/release/{cid}", headers=s).json()["case"]
    assert (
        case["status"] == "refused" and case["refusal_reason"] == "no active lien on this deposit"
    )

    bank_release.refuse_with = None
    assert client.post(f"/api/v1/release/{cid}/send", headers=a).status_code == 202
    drain()
    assert client.get(f"/api/v1/release/{cid}", headers=s).json()["case"]["status"] == "closed"

    # A legacy instrument without a SimBank FD closes on the order record and approval.
    other = _accepted(client, bank, number="SB0000054321")
    session.expire_all()
    from app.models import Instrument

    legacy = session.get(Instrument, other)
    assert legacy is not None
    legacy.simbank_fd_number = None
    session.commit()
    cid2 = client.post(
        "/api/v1/release",
        json={
            "instrument_id": other,
            "embezzlement_matter": False,
            "declarations": DECLARATIONS,
            "reason": "Closure",
        },
        headers=auth(client, "inst_user_a"),
    ).json()["id"]
    _release_docs(client, cid2)
    client.post(f"/api/v1/release/{cid2}/prechecks", headers=s)
    _clear_all(client, cid2)
    client.post(
        f"/api/v1/release/{cid2}/order",
        json={"type": "noc", "reference": "NOC/10", "date": "2026-10-31"},
        headers=auth(client, "bureau"),
    )
    done = client.post(
        f"/api/v1/release/{cid2}/approve", json={"reason": "Evidence reviewed"}, headers=a
    )
    assert done.json()["status"] == "closed"
    assert client.get("/api/v1/release", headers=auth(client, "inst_user_b")).json()["total"] == 0
