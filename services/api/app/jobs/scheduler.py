"""Daily jobs, scheduled through the job table itself: no cron, no APScheduler. The worker calls
`schedule_daily` about once a minute; a kind is queued once per UTC day."""

import sqlite3
from datetime import datetime, time

from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal, engine, utcnow
from app.jobs.queue import enqueue
from app.models import Job

DAILY = ("lifecycle_sweep", "bank_status_sweep", "backup_db")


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


def backup_db() -> str | None:
    """Online SQLite backup into BACKUP_DIR, keeping the newest BACKUP_KEEP copies."""
    if engine.dialect.name != "sqlite":
        return None
    s = get_settings()
    s.backup_dir.mkdir(parents=True, exist_ok=True)
    target = s.backup_dir / f"fdrsetu-{utcnow():%Y%m%d-%H%M%S}.db"
    raw = engine.raw_connection()
    try:
        src = raw.driver_connection
        assert isinstance(src, sqlite3.Connection)
        with sqlite3.connect(target) as dst:
            src.backup(dst)
    finally:
        raw.close()
    for old in sorted(s.backup_dir.glob("fdrsetu-*.db"))[: -s.backup_keep]:
        old.unlink()
    return str(target)
