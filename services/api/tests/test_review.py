"""Step 8: letter check, review-priority flags, decisions with maker-checker, queues."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.errors import AppError
from app.jobs.worker import drain
from app.models import User
from app.models.enums import Decision, Role, Severity
from app.pipeline import letter, priority
from app.pipeline.findings import Finding
from app.rules.loader import RuleView
from app.services import review
from tests import synthetic as syn
from tests.conftest import LAKH, auth, submit, upload

RULES = Path(__file__).parents[1] / "app" / "rules" / "files"


def _rule(name: str) -> RuleView:
    f = json.loads((RULES / f"{name}.json").read_text(encoding="utf-8"))
    return RuleView(
        f["id"], f["name"], f["version"], f["edition"], None, f["source"]["clause"], None,
        f["status"], f["params"],
    )  # fmt: skip


GOOD_LETTER = [
    "We confirm that FDR No SB0000012345 for Rs. 35,00,000/- is held in favour of AICTE.",
    "A lien for Rs. 35,00,000/- has been marked in our records in favour of AICTE.",
    "The deposit is payable on demand without reference to the depositor.",
    "No other clearance is required for premature encashment.",
    "No loan, overdraft or other facility will be granted against the deposit.",
    "The instrument has been verified from our branch records and is genuine.",
    "There is no right of set-off against other liabilities of the depositor.",
    "The deposit will be released only on the written instruction of AICTE.",
]


def _letter(lines: list[str], conf: float = 1.0) -> dict[str, str]:
    check = letter.run([letter.TextLine(t, 1, conf) for t in lines], _rule("letter_clauses").params)
    return {c.clause_id: c.state for c in check.clauses}


def test_good_letter_all_present() -> None:
    states = _letter(GOOD_LETTER)
    assert set(states.values()) == {"present"}, states
    check = letter.run(
        [letter.TextLine(t, 1, 1.0) for t in GOOD_LETTER], _rule("letter_clauses").params
    )
    assert check.overall == "all_present" and check.lien_amount == 35 * LAKH


def test_letter_conditional_missing_and_contradictory() -> None:
    lines = [*GOOD_LETTER]
    lines[2] = "The deposit is payable on demand, subject to dues payable to the bank."
    lines[6] = "Interest will be credited annually."  # set-off clause removed
    lines.append("However, an overdraft may be granted to the depositor on request.")
    states = _letter(lines)
    assert states["payable_on_demand"] == "conditional"
    assert states["no_set_off"] == "absent"
    assert states["no_facility"] == "contradictory"
    assert states["identity_beneficiary"] == "present"


def test_unclear_negation_is_cannot_tell() -> None:
    states = _letter(GOOD_LETTER, conf=0.6)
    assert states["no_facility"] == "cannot_tell"  # negation clause
    assert states["identity_beneficiary"] == "present"  # no negation involved


def test_priority_points_and_critical_override() -> None:
    rule = _rule("review_priority")

    def f(sev: Severity) -> Finding:
        return Finding("x", f"r_{sev}", "x@1", "o", sev, "m")

    assert priority.score([f(Severity.INFO)], rule)[0] == "low"
    assert priority.score([f(Severity.MEDIUM)], rule)[0] == "medium"
    assert priority.score([f(Severity.MEDIUM), f(Severity.MEDIUM)], rule)[0] == "high"
    level, reasons = priority.score([f(Severity.LOW), f(Severity.CRITICAL)], rule)
    assert level == "critical" and reasons[0]["points"] == 12


def test_maturity_value_plausibility() -> None:
    rule = _rule("maturity_value")
    args = (35 * LAKH, "7.00", date(2024, 7, 1), date(2034, 7, 1))
    assert priority.maturity_value(*args, 6_950_000 * 100, rule) == []  # quarterly compounding
    (flag,) = priority.maturity_value(*args, 90 * LAKH, rule)
    assert flag.severity is Severity.LOW and set(flag.evidence["computed"]) == {
        "simple",
        "annual",
        "quarterly",
    }


def _case(client: TestClient, iid: int) -> dict[str, Any]:
    r = client.get(f"/api/v1/cases/{iid}", headers=auth(client, "scrutiny"))
    assert r.status_code == 200, r.text
    return dict(r.json())


def test_letter_upload_feeds_flags_and_priority(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    assert {c["rule_id"] for c in _case(client, iid)["checks"]} >= {"missing_document"}

    lines = [*GOOD_LETTER]
    lines[4] = "A loan may be granted against the deposit at the request of the depositor."
    upload(client, iid, syn.text_pdf(lines), "bank_letter", "letter.pdf")
    drain()
    case = _case(client, iid)
    states = {r["clause_id"]: r["state"] for r in case["letter_results"]}
    assert states["no_facility"] == "contradictory"
    assert "missing_document" not in {c["rule_id"] for c in case["checks"]}
    assert case["instrument"]["review_priority"] == "critical"
    assert case["instrument"]["priority_reasons"][0]["rule_id"] == "letter_no_facility"


def test_low_risk_accept_is_final(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    upload(client, iid, syn.text_pdf(GOOD_LETTER), "bank_letter", "letter.pdf")
    drain()
    s = auth(client, "scrutiny")
    assert _case(client, iid)["instrument"]["review_priority"] in ("low", "medium")
    queue = client.get("/api/v1/queues/needs_review", headers=s).json()
    assert [i["id"] for i in queue["items"]] == [iid]

    no_reason = client.post(f"/api/v1/cases/{iid}/decision", json={"decision": "accept"}, headers=s)
    assert no_reason.status_code == 422
    r = client.post(
        f"/api/v1/cases/{iid}/decision",
        json={"decision": "accept", "reason": "All checks clear"},
        headers=s,
    )
    assert r.status_code == 201, r.text
    assert r.json()["state"] == "final"
    inst = _case(client, iid)["instrument"]
    assert inst["decision_status"] == "accepted" and inst["lifecycle_status"] == "active"
    again = client.post(
        f"/api/v1/cases/{iid}/decision",
        json={"decision": "reject", "reason": "Second thoughts"},
        headers=s,
    )
    assert again.status_code == 409
    institution = auth(client, "inst_user_a")
    forbidden = client.post(
        f"/api/v1/cases/{iid}/decision", json={"decision": "accept", "reason": "self"},
        headers=institution,
    )  # fmt: skip
    assert forbidden.status_code == 403


def test_high_risk_accept_needs_a_different_approver(
    client: TestClient, bank: syn.FakeBank, session: Session, seed: dict[str, int]
) -> None:
    cert = bank.add(syn.certificate())
    edited = syn.advice_pdf(cert, qr=syn.token(cert), **{"Principal Amount": "Rs. 53,00,000/-"})
    iid = submit(client, edited)
    assert _case(client, iid)["instrument"]["review_priority"] == "critical"
    s = auth(client, "scrutiny")
    r = client.post(
        f"/api/v1/cases/{iid}/decision",
        json={"decision": "accept", "reason": "Bank confirmed by phone"},
        headers=s,
    )
    assert r.json()["state"] == "awaiting_approval"
    assert _case(client, iid)["instrument"]["decision_status"] == "undecided"
    waiting = client.get("/api/v1/queues/awaiting_approval", headers=s).json()
    assert waiting["total"] == 1
    assert client.get("/api/v1/queues/needs_review", headers=s).json()["total"] == 0

    # Maker-checker: the person who decided cannot approve, even with the approver role.
    maker = session.get(User, seed["scrutiny"])
    assert maker is not None
    maker.role = Role.APPROVER
    session.commit()
    with pytest.raises(AppError) as err:
        review.approve(session, maker, iid, True, "approving my own", None)
    assert err.value.code == "MAKER_CHECKER"

    r = client.post(
        f"/api/v1/cases/{iid}/approve",
        json={"approve": True, "reason": "Reviewed evidence"},
        headers=auth(client, "approver"),
    )
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "approved"
    assert _case(client, iid)["instrument"]["decision_status"] == "accepted"


def test_refer_hold_and_send_back(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    s, a = auth(client, "scrutiny"), auth(client, "approver")
    client.post(
        f"/api/v1/cases/{iid}/decision", json={"decision": "hold", "reason": "Ask bank"}, headers=s
    )
    assert client.get("/api/v1/queues/awaiting_bank_reply", headers=s).json()["total"] == 1
    assert client.post(f"/api/v1/cases/{iid}/notes", json={"body": "Called"}, headers=s).is_success

    other = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)), number="SB0000099999")
    client.post(
        f"/api/v1/cases/{other}/decision",
        json={"decision": Decision.REFER, "reason": "Unusual layout"},
        headers=s,
    )
    bad = client.post(
        f"/api/v1/cases/{other}/approve", json={"approve": True, "reason": "ok"}, headers=a
    )
    assert bad.status_code == 422  # a referral needs the approver's own decision
    back = client.post(
        f"/api/v1/cases/{other}/approve", json={"approve": False, "reason": "Decide it"}, headers=a
    )
    assert back.json()["state"] == "sent_back"
    assert other in [
        i["id"] for i in client.get("/api/v1/queues/needs_review", headers=s).json()["items"]
    ]
    assert client.get("/api/v1/queues/nope", headers=s).status_code == 404
    timeline = client.get(f"/api/v1/cases/{other}/timeline", headers=s).json()
    assert {e["action"] for e in timeline["items"]} >= {"case.decision", "case.send_back"}
