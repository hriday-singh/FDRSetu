"""Signed release instructions: every pass and fail case from PLAN 13, plus demo events."""

import uuid
from datetime import timedelta
from typing import Any

import pymupdf
import pytest
from fastapi.testclient import TestClient

from sealing import Ed25519PrivateKey, public_key_from_b64, public_key_to_b64, sign, verify
from simbank.db import utcnow

AICTE = Ed25519PrivateKey.generate()
FD = {
    "holder_names": ["Alpha Educational Trust", "AICTE"],
    "principal": 1_500_000 * 100,
    "rate": "7.00",
    "issue_date": "2024-07-01",
    "maturity_date": "2034-07-01",
}


@pytest.fixture
def fd(client: TestClient) -> dict[str, Any]:
    r = client.post(
        "/admin/keys",
        json={"key_id": "aicte-1", "public_key": public_key_to_b64(AICTE.public_key())},
    )
    assert r.status_code == 201
    cert: dict[str, Any] = client.post("/fd", json=FD).json()["certificate"]
    return cert


def instruction(
    cert: dict[str, Any], key: Ed25519PrivateKey = AICTE, **over: Any
) -> dict[str, Any]:
    now = utcnow()
    body: dict[str, Any] = {
        "instruction_id": uuid.uuid4().hex,
        "bank_id": "SIMBANK",
        "fd_number": cert["fd_number"],
        "action": "RELEASE_LIEN",
        "amount": cert["lien"]["amount"],
        "clearance_hash": "a" * 64,
        "maker": "u2",
        "checker": "u3",
        "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(minutes=15)).isoformat(),
        "nonce": uuid.uuid4().hex,
    }
    body.update(over)
    return sign(body, key, "aicte-1")


def _bank_keys(client: TestClient) -> dict[str, Any]:
    pk = client.get("/public-key").json()
    return {pk["key_id"]: public_key_from_b64(pk["public_key"])}


def test_valid_instruction_accepted_then_replay_refused(
    client: TestClient, fd: dict[str, Any]
) -> None:
    ins = instruction(fd)
    r = client.post("/release", json=ins)
    assert r.status_code == 200
    ack = verify(r.json(), _bank_keys(client))  # the acknowledgement is signed
    assert ack["status"] == "accepted" and ack["instruction_id"] == ins["instruction_id"]
    status = client.get(f"/fd/{fd['fd_number']}/status").json()
    assert status["lien_active"] is False

    replay = client.post("/release", json=ins)
    assert replay.status_code == 409
    assert "lien" in replay.json()["reason"] or "nonce" in replay.json()["reason"]
    fresh_nonce_replay = client.post("/release", json=instruction(fd))
    assert fresh_nonce_replay.json()["reason"] == "no active lien on this deposit"


def test_reused_nonce_refused(client: TestClient, fd: dict[str, Any]) -> None:
    first = instruction(fd, amount=1)  # refused on amount, nonce still spent
    assert client.post("/release", json=first).json()["reason"] == "amount does not match the lien"
    second = instruction(fd, nonce=first["nonce"])
    assert client.post("/release", json=second).json()["reason"] == "nonce already used (replay)"


@pytest.mark.parametrize(
    ("build", "reason"),
    [
        (lambda c: {**instruction(c), "amount": 1}, "instruction signature does not verify"),
        (lambda c: instruction(c, key=Ed25519PrivateKey.generate()), "signature does not verify"),
        (
            lambda c: instruction(
                c,
                issued_at=(utcnow() - timedelta(minutes=20)).isoformat(),
                expires_at=(utcnow() - timedelta(minutes=5)).isoformat(),
            ),
            "instruction has expired",
        ),
        (lambda c: instruction(c, clearance_hash=""), "clearance hash missing"),
        (lambda c: instruction(c, checker="u2"), "maker and checker must be two different people"),
        (
            lambda c: instruction(c, amount=c["lien"]["amount"] - 1),
            "amount does not match the lien",
        ),
        (lambda c: instruction(c, fd_number="SB0000000000"), "fixed deposit not found"),
        (
            lambda c: {**instruction(c), "key_id": "someone-else"},
            "instruction signed with an unknown key",
        ),
    ],
    ids=["edited", "wrong_key", "expired", "no_hash", "same_person", "amount", "no_fd", "unknown"],
)
def test_refusals_are_signed_with_reason(
    client: TestClient, fd: dict[str, Any], build: Any, reason: str
) -> None:
    r = client.post("/release", json=build(fd))
    assert r.status_code == 409
    reply = verify(r.json(), _bank_keys(client))
    assert reply["status"] == "refused" and reason in reply["reason"]
    assert client.get(f"/fd/{fd['fd_number']}/status").json()["lien_active"] is True


def test_premature_closure_refused_while_lien_active(
    client: TestClient, fd: dict[str, Any]
) -> None:
    close = {"fd_number": fd["fd_number"], "event": "close"}
    assert client.post("/demo/event", json=close).status_code == 409
    assert client.post("/release", json=instruction(fd)).status_code == 200
    closed = client.post("/demo/event", json=close)
    assert closed.status_code == 200 and closed.json()["closed"] is True


def test_demo_loan_shows_in_signed_status(client: TestClient, fd: dict[str, Any]) -> None:
    r = client.post("/demo/event", json={"fd_number": fd["fd_number"], "event": "take_loan"})
    assert r.status_code == 200
    status = verify(client.get(f"/fd/{fd['fd_number']}/status").json(), _bank_keys(client))
    assert status["facility_taken"] is True


def test_letters_and_admin_pages(client: TestClient, fd: dict[str, Any]) -> None:
    texts = {}
    for quality in ("good", "weak", "conditional", "contradictory"):
        r = client.get(f"/letter/{fd['fd_number']}", params={"quality": quality})
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
        with pymupdf.open(stream=r.content, filetype="pdf") as doc:
            texts[quality] = " ".join(doc[0].get_text().split())
    assert all("SIMULATED BANK" in t and "SYNTHETIC TEST DATA" in t for t in texts.values())
    assert "set-off" in texts["good"] and "set-off" not in texts["weak"]
    assert "subject to dues" in texts["conditional"]
    assert "overdraft may be granted" in texts["contradictory"]

    home = client.get("/admin")
    assert (
        home.status_code == 200 and "SIMULATED BANK" in home.text and fd["fd_number"] in home.text
    )
    form = client.post(
        f"/admin/fd/{fd['fd_number']}/event", data={"event": "close"}, follow_redirects=True
    )
    assert "Refused" in form.text and "lien in favour of the beneficiary is active" in form.text
