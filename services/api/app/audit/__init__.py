"""Hash-chained, append-only audit log. Each row hashes its content plus the previous row's hash."""

import hashlib
import json
from typing import Any

from pydantic_core import to_jsonable_python
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import AuditLog

GENESIS = "0" * 64


def _digest(row: AuditLog) -> str:
    body = {
        "prev_hash": row.prev_hash,
        "actor_id": row.actor_id,
        "action": row.action,
        "entity": row.entity,
        "entity_id": row.entity_id,
        "old": row.old_json,
        "new": row.new_json,
        "reason": row.reason,
        "rule_version": row.rule_version,
        # SQLite drops tzinfo on the way back, so hash the naive UTC value.
        "at": row.at.replace(tzinfo=None).isoformat(),
    }
    data = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def write(
    session: Session,
    *,
    actor_id: int | None,
    action: str,
    entity: str,
    entity_id: int | str,
    old: Any = None,
    new: Any = None,
    reason: str | None = None,
    rule_version: str | None = None,
) -> AuditLog:
    """Add an audit row to the caller's transaction. The caller commits."""
    prev = session.scalar(select(AuditLog.hash).order_by(AuditLog.id.desc()).limit(1))
    row = AuditLog(
        actor_id=actor_id,
        action=action,
        entity=entity,
        entity_id=str(entity_id),
        old_json=to_jsonable_python(old),
        new_json=to_jsonable_python(new),
        reason=reason,
        rule_version=rule_version,
        prev_hash=prev or GENESIS,
        at=utcnow(),
    )
    row.hash = _digest(row)
    session.add(row)
    session.flush()
    return row


def verify_chain(session: Session) -> int | None:
    """Return the id of the first row that breaks the chain, or None if it is intact."""
    prev = GENESIS
    # ponytail: full scan, fine for the bureau's volume; checkpoint hashes if it grows to millions
    for row in session.scalars(select(AuditLog).order_by(AuditLog.id)):
        if row.prev_hash != prev or row.hash != _digest(row):
            return row.id
        prev = row.hash
    return None
