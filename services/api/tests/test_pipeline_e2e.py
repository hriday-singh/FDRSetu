"""Upload -> worker extraction -> checks -> seal check, through the API with a fake bank."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.jobs.worker import drain
from sealing import Ed25519PrivateKey, sign
from tests import synthetic as syn
from tests.conftest import auth, fdr_body, submit


def _case(client: TestClient, iid: int) -> dict[str, Any]:
    r = client.get(f"/api/v1/cases/{iid}", headers=auth(client, "scrutiny"))
    assert r.status_code == 200, r.text
    return dict(r.json())


def _flags(case: dict[str, Any]) -> set[str]:
    return {c["rule_id"] for c in case["checks"] if c["severity"] != "info"}


def test_valid_seal_end_to_end(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    case = _case(client, iid)
    inst = case["instrument"]
    assert inst["processing_status"] == "ready_for_review"
    assert inst["confirmation_status"] == "seal_valid"
    assert inst["simbank_fd_number"] == cert["fd_number"]
    assert case["seal_checks"][0]["result"] == "seal_valid"
    fields = {f["field_name"]: f for f in case["fields"]}
    assert fields["principal"]["value"] == str(cert["principal"])
    assert fields["principal"]["method"] == "text_layer" and fields["principal"]["box"]
    assert case["documents"][0]["detected_kind"] == "fdr_advice"
    compare = {c["rule_id"]: c["outcome"] for c in case["checks"] if c["stage"] == "compare"}
    assert compare["compare_principal"] == "exact" and compare["compare_number"] == "exact"
    assert "seal_check" not in _flags(case)


def test_edited_amount_is_seal_mismatch(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    forged = syn.advice_pdf(
        cert,
        qr=syn.token(cert),
        **{
            "Principal Amount": "Rs. 85,00,000.00/-",
            "Amount in Words": "Rupees Eighty Five Lakh Only",
        },
    )
    iid = submit(client, forged)
    case = _case(client, iid)
    seal = case["seal_checks"][0]
    assert seal["result"] == "seal_mismatch"
    assert [d["field"] for d in seal["differences_json"] if d["kind"] == "different"] == [
        "principal"
    ]
    assert case["instrument"]["confirmation_status"] == "discrepancy"
    assert {"seal_check", "compare_principal"} <= _flags(case)


def test_unsealed_and_unknown_issuer(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert))  # no QR
    assert _case(client, iid)["seal_checks"][0]["result"] == "unsealed"

    rogue_key = Ed25519PrivateKey.generate()
    rogue = bank.add(sign({**cert, "cert_id": "f" * 32}, rogue_key, syn.BANK_KEY_ID))
    iid = submit(client, syn.advice_pdf(rogue, qr=syn.token(rogue)), name="rogue.pdf")
    case = _case(client, iid)
    assert case["seal_checks"][0]["result"] == "unknown_issuer"
    assert case["instrument"]["confirmation_status"] == "unconfirmed"


def test_words_mismatch_and_duplicate_key_across_institutions(
    client: TestClient, bank: syn.FakeBank
) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, words="Rupees Thirty Lakh Only"))
    assert "amount_words_match" in _flags(_case(client, iid))

    b = auth(client, "inst_user_b")
    body = fdr_body(number="SB-0000012345", ifsc="SIMB0123456", holders=["Beta Society"])
    other = client.post("/api/v1/instruments", json=body, headers=b).json()["id"]
    client.post(f"/api/v1/cases/{other}/checks", headers=auth(client, "scrutiny"))
    drain()
    assert "structured_key_other_institution" in _flags(_case(client, other))


def test_reviewer_correction_keeps_original(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(
        client,
        syn.advice_pdf(cert, qr=syn.token(cert), **{"Principal Amount": "Rs. 35,00,0O0.00/-"}),
    )
    case = _case(client, iid)
    doc_id = case["documents"][0]["id"]
    s = auth(client, "scrutiny")
    r = client.post(
        f"/api/v1/cases/{iid}/fields/principal/correct",
        headers=s,
        json={"document_id": doc_id, "value": "Rs 35,00,000", "reason": "Read scan"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["corrected_value"] == "350000000" and r.json()["review_status"] == "corrected"
    drain()
    case = _case(client, iid)
    principal = next(f for f in case["fields"] if f["field_name"] == "principal")
    assert principal["normalised"] != principal["corrected_value"]  # original kept
    assert case["seal_checks"][0]["result"] == "seal_valid"
    bad = client.post(
        f"/api/v1/cases/{iid}/fields/principal/correct",
        headers=s,
        json={"document_id": doc_id, "value": "lots", "reason": "x" * 5},
    )
    assert bad.status_code == 422
    assert (
        client.post(
            f"/api/v1/cases/{iid}/fields/principal/correct",
            headers=auth(client, "auditor"),
            json={"document_id": doc_id, "value": "1", "reason": "nope"},
        ).status_code
        == 403
    )


def test_amount_rules_on_case(client: TestClient, bank: syn.FakeBank) -> None:
    a = auth(client, "inst_user_a")
    app_id = client.post(
        "/api/v1/applications",
        headers=a,
        json={
            "academic_year": "2026-27",
            "type": "new_institution",
            "programmes": [{"discipline": "engineering", "level": "ug"}],
        },
    ).json()["id"]
    cert = bank.add(syn.certificate(principal=20 * syn.LAKH))
    iid = submit(
        client,
        syn.advice_pdf(cert, qr=syn.token(cert)),
        application_id=app_id,
        principal=20 * syn.LAKH,
    )
    required = next(c for c in _case(client, iid)["checks"] if c["rule_id"] == "required_deposit")
    assert required["outcome"] == "shortfall"
    assert required["evidence_json"]["shortfall"] == 15 * syn.LAKH
    assert required["evidence_json"]["rules"][0]["clause"] == "1.12 / Table 1.4"


@pytest.mark.ocr
def test_scan_goes_through_ocr(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    scan = syn.as_scan(syn.advice_pdf(cert, qr=syn.token(cert)), rotate=1.5)
    iid = submit(client, scan, name="scan.png")
    case = _case(client, iid)
    fields = {f["field_name"]: f for f in case["fields"]}
    assert fields["principal"]["method"] == "ocr"
    assert fields["principal"]["value"] == str(cert["principal"])
    assert case["seal_checks"][0]["result"] == "seal_valid"
