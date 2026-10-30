import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import Session

from app import audit
from tests.conftest import PASSWORD, auth


def test_login_me_and_error_shape(client: TestClient, seed: dict[str, int]) -> None:
    headers = auth(client, "scrutiny")
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["role"] == "scrutiny"

    bad = client.post(
        "/api/v1/auth/login", json={"email": "scrutiny@test.local", "password": "nope"}
    )
    assert bad.status_code == 401
    err = bad.json()["error"]
    assert err["code"] == "INVALID_CREDENTIALS" and err["request_id"]

    assert client.get("/api/v1/auth/me").json()["error"]["code"] == "UNAUTHORIZED"


def test_refresh_rotates_and_reuse_revokes_family(client: TestClient, seed: dict[str, int]) -> None:
    client.post("/api/v1/auth/login", json={"email": "admin@test.local", "password": PASSWORD})
    first = client.cookies.get("refresh_token")
    assert first

    r = client.post("/api/v1/auth/refresh")
    assert r.status_code == 200
    second = client.cookies.get("refresh_token")
    assert second and second != first

    # Replaying the rotated token kills the family, including the newest token.
    client.cookies.set("refresh_token", first, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401
    client.cookies.set("refresh_token", second, path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_logout_revokes(client: TestClient, seed: dict[str, int]) -> None:
    client.post("/api/v1/auth/login", json={"email": "admin@test.local", "password": PASSWORD})
    token = client.cookies.get("refresh_token")
    assert client.post("/api/v1/auth/logout").status_code == 204
    client.cookies.set("refresh_token", token or "", path="/api/v1/auth")
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_validation_error_shape(client: TestClient, seed: dict[str, int]) -> None:
    r = client.post("/api/v1/auth/login", json={"email": "x"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert r.json()["error"]["details"]["fields"]


def test_audit_chain_verifies_and_is_append_only(session: Session, seed: dict[str, int]) -> None:
    for i in range(3):
        audit.write(session, actor_id=None, action="test", entity="x", entity_id=i, new={"i": i})
    session.commit()
    assert audit.verify_chain(session) is None

    with pytest.raises(DatabaseError, match="append-only"):
        session.execute(text("UPDATE audit_log SET reason = 'edited'"))
    session.rollback()
    with pytest.raises(DatabaseError, match="append-only"):
        session.execute(text("DELETE FROM audit_log"))
    session.rollback()


def test_audit_chain_detects_tampering(session: Session, seed: dict[str, int]) -> None:
    rows = [
        audit.write(session, actor_id=None, action="t", entity="x", entity_id=i) for i in range(3)
    ]
    session.commit()
    # Simulate an attacker who bypassed the triggers.
    session.execute(text("DROP TRIGGER audit_log_no_update"))
    session.execute(
        text("UPDATE audit_log SET action = 'forged' WHERE id = :id"), {"id": rows[1].id}
    )
    session.commit()
    session.expire_all()
    assert audit.verify_chain(session) == rows[1].id
