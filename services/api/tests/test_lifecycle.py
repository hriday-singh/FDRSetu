"""Step 9: lifecycle status, alert windows, renewal expectation, escalation, SimBank status."""

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.jobs import scheduler
from app.jobs.worker import drain
from app.models import Alert
from app.models.enums import LifecycleStatus, Severity
from app.pipeline import lifecycle
from app.services import lifecycle as service
from tests import synthetic as syn
from tests.conftest import auth, fdr_body, submit

MATURITY = date(2034, 7, 1)
WINDOWS = [365, 180, 90, 30, 0]


def test_status_and_windows() -> None:
    assert lifecycle.status_for(None, date(2030, 1, 1), 90) is LifecycleStatus.ACTIVE
    assert lifecycle.status_for(MATURITY, date(2034, 4, 10), 90) is LifecycleStatus.EXPIRING
    assert lifecycle.status_for(MATURITY, MATURITY, 90) is LifecycleStatus.MATURED
    assert lifecycle.maturity_alert(MATURITY, date(2033, 1, 1), WINDOWS) is None
    spec = lifecycle.maturity_alert(MATURITY, date(2034, 6, 10), WINDOWS)
    assert spec is not None and spec.kind == "maturity_30d" and spec.severity is Severity.MEDIUM
    today = lifecycle.maturity_alert(MATURITY, MATURITY, WINDOWS)
    assert today is not None and today.kind == "maturity_0d"
    # Leap year: one day before a 29 February maturity.
    leap = lifecycle.maturity_alert(date(2028, 2, 29), date(2028, 2, 28), WINDOWS)
    assert leap is not None and leap.kind == "maturity_30d"


def test_follow_up_and_escalation() -> None:
    kinds = {a.kind for a in lifecycle.follow_up_alerts(MATURITY, date(2034, 8, 15), 90, 30, False)}
    assert kinds == {"renewal_due", "unclaimed"}
    assert lifecycle.follow_up_alerts(MATURITY, date(2034, 8, 15), 90, 30, True) == []
    assert lifecycle.escalation_level(MATURITY, date(2034, 7, 5), [7, 21]) == 1
    assert lifecycle.escalation_level(MATURITY, date(2034, 7, 8), [7, 21]) == 2
    assert lifecycle.escalation_level(MATURITY, date(2034, 8, 1), [7, 21]) == 3


def _accepted(client: TestClient, bank: syn.FakeBank) -> int:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))
    r = client.post(
        f"/api/v1/cases/{iid}/decision",
        json={"decision": "accept", "reason": "Checks clear"},
        headers=auth(client, "scrutiny"),
    )
    assert r.json()["state"] == "final", r.text
    return iid


def _alerts(session: Session, iid: int) -> dict[str, Alert]:
    session.expire_all()
    return {a.kind: a for a in session.scalars(select(Alert).where(Alert.instrument_id == iid))}


def test_sweep_raises_supersedes_escalates_and_resolves(
    client: TestClient, bank: syn.FakeBank, session: Session
) -> None:
    iid = _accepted(client, bank)
    service.sweep(date(2034, 6, 10))
    alerts = _alerts(session, iid)
    assert set(alerts) == {"maturity_30d", "renewal_due"}
    s = auth(client, "scrutiny")
    assert client.get(f"/api/v1/instruments/{iid}", headers=s).json()["lifecycle_status"] == (
        "expiring"
    )
    assert service.sweep(date(2034, 6, 10))["alerts"] == 0  # idempotent

    service.sweep(date(2034, 8, 15))
    alerts = _alerts(session, iid)
    assert alerts["maturity_30d"].status == "resolved" and alerts["maturity_0d"].status == "open"
    assert alerts["unclaimed"].severity == "high"
    assert alerts["renewal_due"].level == 3  # 45 days past due
    counts = client.get("/api/v1/dashboard/counts", headers=s).json()
    assert counts["matured"] == 1 and counts["open_alerts"] >= 3

    renewal = fdr_body(
        number="SB0000077777", issue_date="2034-07-01", maturity_date="2044-07-01",
        reason="Renewed on maturity",
    )  # fmt: skip
    r = client.post(
        f"/api/v1/instruments/{iid}/renewal", json=renewal, headers=auth(client, "inst_user_a")
    )
    assert r.status_code == 201, r.text
    service.sweep(date(2034, 8, 16))
    assert {a.status for a in _alerts(session, iid).values()} == {"resolved"}


def test_bank_status_catches_a_loan(
    client: TestClient, bank: syn.FakeBank, session: Session
) -> None:
    iid = _accepted(client, bank)
    s = auth(client, "scrutiny")
    assert client.post(f"/api/v1/instruments/{iid}/bank-status", headers=s).status_code == 202
    drain()
    assert client.get(f"/api/v1/instruments/{iid}", headers=s).json()["confirmation_status"] == (
        "confirmed_simulator"
    )

    bank.status["SB0000012345"]["facility_taken"] = True
    assert service.bank_status_sweep() == 1
    drain()
    case = client.get(f"/api/v1/cases/{iid}", headers=s).json()
    assert case["instrument"]["confirmation_status"] == "discrepancy"
    (alert,) = [a for a in case["alerts"] if a["kind"] == "bank_facility_taken"]
    assert alert["severity"] == "critical"
    assert case["confirmations"][0]["status"] == "discrepancy"

    critical = client.get("/api/v1/alerts", params={"severity": "critical"}, headers=s).json()
    assert critical["total"] == 1
    other = client.get("/api/v1/alerts", headers=auth(client, "inst_user_b")).json()
    assert other["total"] == 0
    acked = client.post(
        f"/api/v1/alerts/{alert['id']}/ack", json={"reason": "Bank contacted"}, headers=s
    )
    assert acked.json()["status"] == "acked"


def test_tampered_status_is_not_trusted(client: TestClient, bank: syn.FakeBank) -> None:
    iid = _accepted(client, bank)
    real = bank.signed_status
    bank.signed_status = lambda n: {**real(n), "lien_active": True, "facility_taken": False,
                                    "as_of": "2030-01-01"}  # fmt: skip
    client.post(f"/api/v1/instruments/{iid}/bank-status", headers=auth(client, "scrutiny"))
    drain()
    case = client.get(f"/api/v1/cases/{iid}", headers=auth(client, "scrutiny")).json()
    assert case["instrument"]["confirmation_status"] == "discrepancy"
    assert {a["kind"] for a in case["alerts"]} == {"bank_unverified"}


def test_daily_schedule_and_backup(seed: dict[str, int]) -> None:
    assert scheduler.schedule_daily() == list(scheduler.DAILY)
    assert scheduler.schedule_daily() == []
    path = scheduler.backup_db()
    assert path is not None and Path(path).stat().st_size > 0


def test_settings_admin_only(client: TestClient, seed: dict[str, int]) -> None:
    body = {"alert_windows_days": [60, 0]}
    assert (
        client.put(
            "/api/v1/admin/settings", json=body, headers=auth(client, "scrutiny")
        ).status_code
        == 403
    )
    r = client.put("/api/v1/admin/settings", json=body, headers=auth(client, "admin"))
    assert r.json()["alert_windows_days"] == [60, 0] and r.json()["unclaimed_after_days"] == 30
    bad = {"escalate_after_days": [-1, 5]}
    assert (
        client.put("/api/v1/admin/settings", json=bad, headers=auth(client, "admin")).status_code
        == 422
    )
