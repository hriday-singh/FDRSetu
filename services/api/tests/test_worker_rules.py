from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import utcnow
from app.jobs import worker
from app.jobs.queue import enqueue
from app.models import Job
from tests.conftest import auth


def _job(session: Session, kind: str = "boom") -> int:
    job = enqueue(session, kind, {})
    session.commit()
    return job.id


def test_failing_job_backs_off_then_fails(session: Session, monkeypatch: object) -> None:
    calls: list[str] = []
    worker.HANDLERS["boom"] = (
        lambda p: (_ for _ in ()).throw(RuntimeError("bad")),
        lambda p, err: calls.append(err),
    )
    try:
        jid = _job(session)
        assert worker.run_one()
        session.expire_all()
        job = session.get(Job, jid)
        assert job and job.status == "queued" and job.attempts == 1 and "bad" in (job.error or "")
        assert not worker.run_one()  # backing off, not due yet
        for _ in range(2):
            job.run_after = utcnow() - timedelta(seconds=1)
            session.commit()
            assert worker.run_one()
            session.expire_all()
            job = session.get(Job, jid)
            assert job is not None
        assert job.status == "failed" and job.attempts == 3
        assert calls == ["RuntimeError: bad"]
    finally:
        del worker.HANDLERS["boom"]


def test_unknown_kind_and_stuck_requeue(session: Session) -> None:
    jid = _job(session, "nope")
    worker.run_one()
    session.expire_all()
    job = session.get(Job, jid)
    assert job and "no handler" in (job.error or "")

    job.status, job.locked_at = "running", utcnow() - timedelta(hours=1)
    session.commit()
    assert worker.requeue_stuck() == 1


def test_claim_is_exclusive(session: Session) -> None:
    _job(session, "x")
    first, second = worker.claim(), worker.claim()
    assert first is not None and second is None


def test_rules_listing_and_admin_toggle(client: TestClient, seed: dict[str, int]) -> None:
    rules = {
        r["id"]: r for r in client.get("/api/v1/rules", headers=auth(client, "auditor")).json()
    }
    assert rules["concession_50"]["status"] == "pending"
    assert rules["table_1_4"]["clause"] == "1.12 / Table 1.4" and rules["table_1_4"]["page"] == 10

    body = {"status": "confirmed", "reason": "Checked against AICTE-hosted addendum"}
    assert (
        client.post(
            "/api/v1/rules/concession_50/status", json=body, headers=auth(client, "scrutiny")
        ).status_code
        == 403
    )
    r = client.post("/api/v1/rules/concession_50/status", json=body, headers=auth(client, "admin"))
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    assert client.get("/api/v1/rules/nope", headers=auth(client, "admin")).status_code == 404


def test_trusted_key_validation(client: TestClient, seed: dict[str, int]) -> None:
    admin = auth(client, "admin")
    bad = client.post(
        "/api/v1/admin/trusted-keys",
        headers=admin,
        json={"bank_id": "SIMBANK", "key_id": "k", "public_key": "x" * 44},
    )
    assert bad.status_code == 422
    assert (
        client.get("/api/v1/admin/trusted-keys", headers=auth(client, "scrutiny")).status_code
        == 403
    )
