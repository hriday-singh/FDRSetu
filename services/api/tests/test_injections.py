"""Test pipeline discrepancy detection against injected synthetic inconsistencies (PLAN 13)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.jobs.worker import drain
from tests import synthetic as syn
from tests.conftest import auth, fdr_body, submit, upload
from tools.records import INJECTIONS, Injection


def _case(client: TestClient, iid: int) -> dict[str, Any]:
    r = client.get(f"/api/v1/cases/{iid}", headers=auth(client, "scrutiny"))
    assert r.status_code == 200, r.text
    return dict(r.json())


def _flags(case: dict[str, Any]) -> set[str]:
    return {c["rule_id"] for c in case["checks"] if c["severity"] != "info"}


@pytest.mark.parametrize("inj", INJECTIONS, ids=lambda inj: inj.name)
def test_injected_inconsistencies(inj: Injection, client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    qr = syn.token(cert) if inj.sealed else None
    pdf = syn.advice_pdf(cert, qr=qr, **inj.printed)

    iid = submit(client, pdf, **inj.typed)
    case = _case(client, iid)
    flags = _flags(case)

    assert inj.expect <= flags, f"Injection '{inj.name}' missing expected flags: {inj.expect - flags}"


def test_duplicate_submission_cross_institution(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    pdf = syn.advice_pdf(cert, qr=syn.token(cert))

    iid_a = submit(client, pdf)
    case_a = _case(client, iid_a)
    assert "structured_key_other_institution" not in _flags(case_a)

    # Institution B submits the exact same FDR number, bank and IFSC
    body_b = fdr_body(number=cert["fd_number"], bank="SimBank (Simulated)", ifsc="SIMB0123456")
    r = client.post("/api/v1/instruments", json=body_b, headers=auth(client, "inst_user_b"))
    assert r.status_code == 201, r.text
    iid_b = int(r.json()["id"])
    upload(client, iid_b, pdf, "fdr_advice", "fdr_b.pdf", user="inst_user_b")
    drain()

    case_b = _case(client, iid_b)
    flags_b = _flags(case_b)
    assert {"structured_key_other_institution", "duplicate_sha256"} <= flags_b
