"""Daily jobs, scheduled through the job table itself: no cron, no APScheduler. The worker thread
calls `schedule_daily` about once a minute; a kind is queued once per UTC day."""

from datetime import datetime, time

from sqlalchemy import select

from app.db import SessionLocal, utcnow
from app.jobs.queue import enqueue
from app.models import Job

DAILY = ("lifecycle_sweep", "bank_status_sweep")


def schedule_daily(now: datetime | None = None) -> list[str]:
    now = now or utcnow()
    midnight = datetime.combine(now.date(), time(), tzinfo=now.tzinfo)
    queued = []
    with SessionLocal() as session:
        for kind in DAILY:
            # ponytail: two workers can both queue the same day's job; every daily job is idempotent
            exists = session.scalar(
                select(Job.id).where(Job.kind == kind, Job.created_at >= midnight).limit(1)
            )
            if exists is None:
                enqueue(session, kind, {"day": now.date().isoformat()})
                queued.append(kind)
        session.commit()
    return queued
