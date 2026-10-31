"""Injected inconsistencies (tools/records.py) through the real pipeline, plus false flags on a
clean record. Synthetic data only."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from tools.records import INJECTIONS, Injection

from app.jobs.worker import drain
from tests import synthetic as syn
from tests.conftest import auth, submit, upload
from tests.test_review import GOOD_LETTER

# Flags a clean, sealed, fully documented record may still carry (advisory, not injected).
CLEAN_ALLOWED: set[str] = set()


def _flags(client: TestClient, iid: int) -> set[str]:
    case = client.get(f"/api/v1/cases/{iid}", headers=auth(client, "scrutiny")).json()
    return {c["rule_id"] for c in case["checks"] if c["severity"] != "info"}


def _run(client: TestClient, bank: syn.FakeBank, inj: Injection) -> set[str]:
    cert = bank.add(syn.certificate())
    pdf = syn.advice_pdf(cert, qr=syn.token(cert) if inj.sealed else None, **inj.printed)
    iid = submit(client, pdf, **inj.typed)
    upload(client, iid, syn.text_pdf(GOOD_LETTER), "bank_letter", "letter.pdf")
    drain()
    return _flags(client, iid)


def test_clean_record_has_no_flags(client: TestClient, bank: syn.FakeBank) -> None:
    assert _run(client, bank, Injection("clean")) <= CLEAN_ALLOWED


@pytest.mark.parametrize("inj", INJECTIONS, ids=[i.name for i in INJECTIONS])
def test_injection_detected(client: TestClient, bank: syn.FakeBank, inj: Injection) -> None:
    flags = _run(client, bank, inj)
    assert inj.expect <= flags, (inj.name, sorted(flags))


def test_reused_number_and_rescan(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    pdf = syn.advice_pdf(cert, qr=syn.token(cert))
    first = submit(client, pdf)
    b = auth(client, "inst_user_b")
    body: dict[str, Any] = {
        "route": "legacy_fdr", "bank": "SimBank (Simulated)", "ifsc": "SIMB0123456",
        "number": "SB0000012345", "holders": ["Beta Society", "AICTE"], "principal": 35 * syn.LAKH,
        "issue_date": "2024-07-01", "maturity_date": "2034-07-01", "rate": "7.00",
        "lien_beneficiary": "AICTE", "lien_amount": 35 * syn.LAKH,
    }  # fmt: skip
    other = client.post("/api/v1/instruments", json=body, headers=b).json()["id"]
    upload(client, other, pdf, "fdr_advice", user="inst_user_b")  # same file, same number
    drain()
    flags = _flags(client, other)
    assert "structured_key_other_institution" in flags and "duplicate_sha256" in flags
    assert first != other
