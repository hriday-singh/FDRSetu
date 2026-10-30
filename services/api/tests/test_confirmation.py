"""Step 12: manual bank confirmation tracker, request PDF, official-domain rule; admin users."""

import pymupdf
from fastapi.testclient import TestClient

from tests import synthetic as syn
from tests.conftest import auth, submit

REPLY = {
    "outcome": "confirmed",
    "channel": "email",
    "reply_date": "2026-10-30",
    "as_of_date": "2026-10-30",
    "scope": "Deposit active, lien recorded, no facility",
}


def _contact(client: TestClient) -> int:
    r = client.post(
        "/api/v1/admin/bank-contacts",
        json={
            "bank": "SimBank (Simulated)",
            "office": "Demo Branch",
            "officer": "Branch Manager",
            "email": "manager@simbank.example",
            "official_domain": "SimBank.example",
        },
        headers=auth(client, "admin"),
    )
    assert r.status_code == 201, r.text
    assert r.json()["official_domain"] == "simbank.example"
    return int(r.json()["id"])


def test_request_pdf_and_official_reply_confirms(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    s = auth(client, "scrutiny")
    contact = _contact(client)
    r = client.post(
        f"/api/v1/instruments/{iid}/confirmation-request", json={"contact_id": contact}, headers=s
    )
    assert r.status_code == 201 and r.headers["content-type"] == "application/pdf"
    ref, cid = r.headers["x-request-ref"], int(r.headers["x-confirmation-id"])
    with pymupdf.open(stream=r.content, filetype="pdf") as doc:
        text = doc[0].get_text()
    assert ref in text and "SYNTHETIC TEST DATA" in text and "SB0000012345" in text
    assert client.get("/api/v1/queues/awaiting_bank_reply", headers=s).json()["total"] == 1
    again = client.get(f"/api/v1/confirmations/{cid}/pdf", headers=s)
    assert again.status_code == 200 and again.headers["x-request-ref"] == ref

    reply = client.post(
        f"/api/v1/instruments/{iid}/confirmation-reply",
        json={**REPLY, "confirmation_id": cid, "reply_from": "manager@mail.simbank.example"},
        headers=s,
    )
    assert reply.status_code == 200, reply.text
    assert reply.json()["status"] == "confirmed" and reply.json()["reply_domain"] == (
        "mail.simbank.example"
    )
    inst = client.get(f"/api/v1/instruments/{iid}", headers=s).json()
    assert inst["confirmation_status"] == "confirmed_manual" and inst["review_wait"] is None
    twice = client.post(
        f"/api/v1/instruments/{iid}/confirmation-reply",
        json={**REPLY, "confirmation_id": cid, "reply_from": "manager@simbank.example"},
        headers=s,
    )
    assert twice.status_code == 409


def test_unofficial_sender_never_confirms(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert))  # unsealed
    s = auth(client, "scrutiny")
    contact = _contact(client)
    cid = int(
        client.post(
            f"/api/v1/instruments/{iid}/confirmation-request",
            json={"contact_id": contact},
            headers=s,
        ).headers["x-confirmation-id"]
    )
    r = client.post(
        f"/api/v1/instruments/{iid}/confirmation-reply",
        json={**REPLY, "confirmation_id": cid, "reply_from": "manager@simbank-example.com"},
        headers=s,
    )
    assert r.json()["status"] == "unverified_sender"
    inst = client.get(f"/api/v1/instruments/{iid}", headers=s).json()
    assert inst["confirmation_status"] == "unconfirmed"
    other = client.post(
        f"/api/v1/instruments/{iid}/confirmation-request",
        json={},
        headers=auth(client, "inst_user_a"),
    )
    assert other.status_code == 403


def test_admin_manages_users(client: TestClient, seed: dict[str, int]) -> None:
    admin = auth(client, "admin")
    body = {
        "name": "New Vigilance Desk",
        "email": "Vig2@test.local",
        "role": "clearance",
        "password": "long enough password",
    }
    assert client.post("/api/v1/admin/users", json=body, headers=admin).status_code == 422
    r = client.post("/api/v1/admin/users", json={**body, "unit": "vigilance"}, headers=admin)
    assert r.status_code == 201 and r.json()["email"] == "vig2@test.local"
    dup = client.post("/api/v1/admin/users", json={**body, "unit": "vigilance"}, headers=admin)
    assert dup.status_code == 409
    uid = r.json()["id"]
    off = client.post(
        f"/api/v1/admin/users/{uid}/deactivate", json={"reason": "Left"}, headers=admin
    )
    assert off.json()["is_active"] is False
    login = client.post(
        "/api/v1/auth/login", json={"email": "vig2@test.local", "password": body["password"]}
    )
    assert login.status_code == 401
    assert (
        client.post("/api/v1/admin/users", json=body, headers=auth(client, "scrutiny")).status_code
        == 403
    )
