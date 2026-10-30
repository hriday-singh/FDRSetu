"""Admin-editable settings. Defaults are design defaults, not AICTE deadlines."""

from typing import Annotated, Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.db import utcnow
from app.models import Setting, User

Days = Annotated[int, Field(ge=0, le=3650)]


class AppSettings(BaseModel):
    alert_windows_days: list[Days] = Field(
        default=[365, 180, 90, 30, 0], min_length=1, max_length=10
    )
    expiring_within_days: Days = 90
    renewal_window_days: Days = 90
    unclaimed_after_days: Days = 30
    # Days past due before escalating to level 2, then level 3.
    escalate_after_days: list[Days] = Field(default=[7, 21], min_length=2, max_length=2)
    bank_status_sweep: bool = True


class AppSettingsPatch(BaseModel):
    alert_windows_days: list[Days] | None = Field(default=None, min_length=1, max_length=10)
    expiring_within_days: Days | None = None
    renewal_window_days: Days | None = None
    unclaimed_after_days: Days | None = None
    escalate_after_days: list[Days] | None = Field(default=None, min_length=2, max_length=2)
    bank_status_sweep: bool | None = None


def load(session: Session) -> AppSettings:
    stored = {s.key: s.value_json for s in session.scalars(select(Setting))}
    return AppSettings(**{k: v for k, v in stored.items() if k in AppSettings.model_fields})


def update(session: Session, actor: User, patch: AppSettingsPatch) -> AppSettings:
    changes: dict[str, Any] = patch.model_dump(exclude_none=True)
    old = load(session).model_dump()
    for key, value in changes.items():
        row = session.get(Setting, key)
        if row is None:
            session.add(Setting(key=key, value_json=value, updated_by=actor.id))
        else:
            row.value_json, row.updated_by, row.updated_at = value, actor.id, utcnow()
    session.flush()
    audit.write(
        session,
        actor_id=actor.id,
        action="settings.update",
        entity="setting",
        entity_id="app",
        old={k: old[k] for k in changes},
        new=changes,
    )
    session.commit()
    return load(session)
