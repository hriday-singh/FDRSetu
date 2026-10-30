from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import Job


def enqueue(
    session: Session, kind: str, payload: dict[str, Any], run_after: datetime | None = None
) -> Job:
    """Add a job to the caller's transaction, so it exists only if the caller commits."""
    job = Job(kind=kind, payload_json=payload, run_after=run_after or utcnow())
    session.add(job)
    session.flush()
    return job
