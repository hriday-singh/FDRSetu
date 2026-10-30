"""Test Lab: runs the same pytest suites as CI and reports "passed X of Y" per check.
Every number is about synthetic data; no real-world accuracy is claimed."""

import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.db import SessionLocal, utcnow
from app.errors import AppError, not_found
from app.jobs.queue import enqueue
from app.models import LabRun, User
from app.models.enums import JobStatus

ROOT = Path(__file__).resolve().parents[4]
NOTICE = "Synthetic test data only. No real-world accuracy is claimed."
TIMEOUT_SECONDS = 900

# (suite, project folder). Each runs `pytest tests` in its own folder: both services name their
# package `app`, so they cannot share one interpreter.
SUITES: list[tuple[str, Path]] = [
    ("sealing", ROOT / "packages" / "sealing"),
    ("simbank", ROOT / "services" / "simbank"),
    ("api", ROOT / "services" / "api"),
]
# Test module -> the check it proves, as shown on the Test Lab page.
LABELS = {
    "test_sealing": "Canonical JSON and Ed25519 signatures",
    "test_simbank": "SimBank sealed certificates and status",
    "test_release": "Signed release protocol",
    "test_amount": "Amount rules (Table 1.4, exemptions, doubling, concession)",
    "test_normalise_stages": "Normalisation, comparison, dates, duplicates",
    "test_pipeline_e2e": "Extraction and seal check end to end",
    "test_review": "Letter check, review priority, decisions",
    "test_letter_corpus": "Letter check on the labelled synthetic corpus",
    "test_injections": "Injected inconsistencies detected",
    "test_lifecycle": "Lifecycle, alerts, escalation, SimBank status",
    "test_confirmation": "Manual bank confirmation",
    "test_auth_audit": "Auth, roles and the audit chain",
    "test_records_documents": "Records, uploads and scoping",
    "test_worker_rules": "Job queue and rule status",
    "test_reports_lab": "Reports and Test Lab",
}


def start(session: Session, actor: User) -> LabRun:
    busy = session.scalar(
        select(LabRun.id).where(LabRun.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]))
    )
    if busy:
        raise AppError("CONFLICT", "A Test Lab run is already in progress", 409, {"run": busy})
    run = LabRun(started_by=actor.id)
    session.add(run)
    session.flush()
    enqueue(session, "lab_run", {"lab_run_id": run.id})
    audit.write(session, actor_id=actor.id, action="lab.run", entity="lab_run", entity_id=run.id)
    session.commit()
    return run


def latest(session: Session, run_id: int | None = None) -> LabRun:
    stmt = select(LabRun).order_by(LabRun.id.desc()).limit(1)
    if run_id is not None:
        stmt = select(LabRun).where(LabRun.id == run_id)
    run = session.scalar(stmt)
    if run is None:
        raise not_found("Test Lab run")
    return run


def parse_junit(xml: str, suite: str) -> list[dict[str, Any]]:
    """Group test cases by module into checks with passed / failed / skipped counts."""
    groups: dict[str, dict[str, Any]] = {}
    for case in ET.fromstring(xml).iter("testcase"):  # noqa: S314 - our own pytest output
        module = (case.get("classname") or "unknown").split(".")
        name = next((m for m in module if m.startswith("test_")), module[-1])
        g = groups.setdefault(
            name,
            {
                "suite": suite,
                "module": name,
                "check": LABELS.get(name, name),
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "cases": [],
            },
        )
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        if failure is not None:
            outcome = "failed"
        elif case.find("skipped") is not None:
            outcome = "skipped"
        else:
            outcome = "passed"
        g[outcome] += 1
        g["cases"].append(
            {
                "name": case.get("name"),
                "outcome": outcome,
                "seconds": round(float(case.get("time") or 0), 2),
                "message": (failure.get("message") or "")[:300] if failure is not None else None,
            }
        )
    for g in groups.values():
        g["total"] = g["passed"] + g["failed"] + g["skipped"]
    return list(groups.values())


def _run_suite(suite: str, folder: Path) -> list[dict[str, Any]]:
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "junit.xml"
        cmd = [sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"]
        proc = subprocess.run(  # noqa: S603 - fixed command, no user input
            [*cmd, f"--junitxml={report}"],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
        if not report.exists():
            tail = (proc.stdout + proc.stderr)[-500:]
            return [
                {
                    "suite": suite,
                    "module": "collection",
                    "check": f"{suite}: suite did not run",
                    "passed": 0,
                    "failed": 1,
                    "skipped": 0,
                    "total": 1,
                    "cases": [{"name": "collection", "outcome": "failed", "message": tail}],
                }
            ]
        return parse_junit(report.read_text(encoding="utf-8"), suite)


def run(run_id: int) -> None:
    with SessionLocal() as session:
        row = session.get(LabRun, run_id)
        if row is None:
            return
        row.status = JobStatus.RUNNING
        session.commit()
    results: list[dict[str, Any]] = []
    error = None
    try:
        for suite, folder in SUITES:
            results.extend(_run_suite(suite, folder))
    except subprocess.TimeoutExpired as exc:
        error = f"timed out after {exc.timeout}s"
    with SessionLocal() as session:
        row = session.get(LabRun, run_id)
        assert row is not None
        row.suites_json, row.error, row.finished_at = results, error, utcnow()
        row.status = JobStatus.FAILED if error else JobStatus.DONE
        audit.write(
            session,
            actor_id=None,
            action="lab.done",
            entity="lab_run",
            entity_id=row.id,
            new={
                "passed": sum(g["passed"] for g in results),
                "total": sum(g["total"] for g in results),
                "error": error,
            },
        )
        session.commit()
