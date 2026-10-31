"""Background job runner. The API starts `run_forever` in a thread on startup (see app/main.py), so
there is no separate worker process to launch. Claiming is one atomic UPDATE ... RETURNING, so a
second runner can be added safely if the queue ever grows."""

import logging
import threading
import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from sqlalchemy import select, update

from app.db import SessionLocal, utcnow
from app.jobs import scheduler
from app.models import Job
from app.models.enums import JobStatus
from app.services import checks, extraction, lab, lifecycle, release, seal

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 30
STUCK_AFTER = timedelta(minutes=15)

Handler = Callable[[dict[str, Any]], object]
OnFailed = Callable[[dict[str, Any], str], None]

HANDLERS: dict[str, tuple[Handler, OnFailed | None]] = {
    "extract_document": (
        lambda p: extraction.extract_document(int(p["document_id"])),
        lambda p, err: extraction.extraction_failed(int(p["document_id"]), err),
    ),
    "run_checks": (lambda p: checks.run_checks(int(p["instrument_id"])), None),
    "seal_check": (lambda p: seal.seal_check(int(p["document_id"])), None),
    "lifecycle_sweep": (lambda p: lifecycle.sweep(), None),
    "bank_status_sweep": (lambda p: lifecycle.bank_status_sweep(), None),
    "bank_status": (lambda p: lifecycle.bank_status(int(p["instrument_id"])), None),
    "lab_run": (lambda p: lab.run(int(p["lab_run_id"])), None),
    "send_release": (
        lambda p: release.send_release(int(p["release_case_id"])),
        lambda p, err: release.send_failed(int(p["release_case_id"]), err),
    ),
}
SCHEDULE_EVERY = 60.0  # seconds


def claim() -> Job | None:
    now = utcnow()
    next_id = (
        select(Job.id)
        .where(Job.status == JobStatus.QUEUED, Job.run_after <= now)
        .order_by(Job.id)
        .limit(1)
        .scalar_subquery()
    )
    stmt = (
        update(Job)
        .where(Job.id == next_id, Job.status == JobStatus.QUEUED)
        .values(status=JobStatus.RUNNING, locked_at=now, attempts=Job.attempts + 1)
        .returning(Job)
    )
    with SessionLocal() as session:
        job = session.scalars(stmt).first()
        session.commit()
        return job


def _finish(job: Job, error: str | None) -> None:
    with SessionLocal() as session:
        row = session.get(Job, job.id)
        assert row is not None
        if error is None:
            row.status, row.error = JobStatus.DONE, None
        elif row.attempts >= MAX_ATTEMPTS:
            row.status, row.error = JobStatus.FAILED, error[:4000]
        else:
            row.status, row.error = JobStatus.QUEUED, error[:4000]
            row.run_after = utcnow() + timedelta(seconds=BACKOFF_SECONDS * 2**row.attempts)
        row.locked_at = None
        session.commit()
        failed = row.status == JobStatus.FAILED
    if failed and (on_failed := HANDLERS.get(job.kind, (None, None))[1]):
        on_failed(job.payload_json, error or "")


def run_one() -> bool:
    """Run the next due job. Returns False when the queue is empty."""
    job = claim()
    if job is None:
        return False
    handler = HANDLERS.get(job.kind)
    try:
        if handler is None:
            raise LookupError(f"no handler for job kind {job.kind!r}")
        handler[0](job.payload_json)
    except Exception as exc:
        log.exception("job %s (%s) failed", job.id, job.kind)
        _finish(job, f"{type(exc).__name__}: {exc}")
    else:
        _finish(job, None)
    return True


def requeue_stuck() -> int:
    """Jobs left running by a crashed worker go back in the queue."""
    with SessionLocal() as session:
        result = session.execute(
            update(Job)
            .where(Job.status == JobStatus.RUNNING, Job.locked_at < utcnow() - STUCK_AFTER)
            .values(status=JobStatus.QUEUED, locked_at=None)
        )
        session.commit()
        return int(getattr(result, "rowcount", 0) or 0)


def drain(limit: int = 1000) -> int:
    """Run due jobs until the queue is empty. Used by tests and one-off scripts."""
    n = 0
    while n < limit and run_one():
        n += 1
    return n


def run_forever(stop: threading.Event) -> None:
    """Run jobs until `stop` is set. Errors in one job never stop the loop."""
    log.info("job runner started, requeued %d stuck jobs", requeue_stuck())
    next_schedule = 0.0
    while not stop.is_set():
        try:
            if time.monotonic() >= next_schedule:
                if queued := scheduler.schedule_daily():
                    log.info("scheduled daily jobs: %s", ", ".join(queued))
                next_schedule = time.monotonic() + SCHEDULE_EVERY
            busy = run_one()
        except Exception:
            log.exception("job runner loop error")  # e.g. database briefly locked
            busy = False
        if not busy:
            stop.wait(1.0)
