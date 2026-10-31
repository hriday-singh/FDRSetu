"""Daily maturity tracking, alerts and escalation; SimBank status checks; alert centre and
dashboard. Dates come only from confirmed (accepted) records. Date arithmetic, not prediction."""

from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import SessionLocal, utcnow
from app.deps import PageParams
from app.errors import AppError, not_found
from app.integrations import simbank
from app.jobs.queue import enqueue
from app.models import (
    Alert,
    BankConfirmation,
    Instrument,
    Job,
    ReleaseCase,
    TrustedKey,
    User,
)
from app.models.enums import (
    AlertStatus,
    ConfirmationStatus,
    DecisionStatus,
    LifecycleStatus,
    Severity,
)
from app.pipeline import lifecycle
from app.repositories import paginate, scope_institution
from app.services import settings as app_settings
from app.services.records import get_instrument
from sealing import SealError, public_key_from_b64, verify

TRACKED = (LifecycleStatus.ACTIVE, LifecycleStatus.EXPIRING, LifecycleStatus.MATURED)
SETTLED = (LifecycleStatus.RENEWED, LifecycleStatus.RELEASED, LifecycleStatus.CLOSED)


def _raise_alert(session: Session, inst_id: int, spec: lifecycle.AlertSpec) -> Alert | None:
    """Insert unless this instrument already has an alert of this kind (the unique index)."""
    if session.scalar(
        select(Alert.id).where(Alert.instrument_id == inst_id, Alert.kind == spec.kind)
    ):
        return None
    alert = Alert(
        instrument_id=inst_id,
        kind=spec.kind,
        due_date=spec.due_date,
        severity=spec.severity,
        message=spec.message,
    )
    try:
        with session.begin_nested():
            session.add(alert)
    except IntegrityError:  # another worker raised it first
        return None
    return alert


def _resolve(session: Session, inst_id: int, kinds: list[str]) -> None:
    stmt = select(Alert).where(
        Alert.instrument_id == inst_id,
        Alert.kind.in_(kinds),
        Alert.status != AlertStatus.RESOLVED,
    )
    for a in session.scalars(stmt):
        a.status = AlertStatus.RESOLVED


def sweep(today: date | None = None) -> dict[str, int]:
    """Recompute lifecycle status, raise maturity, renewal and unclaimed alerts, escalate."""
    today = today or utcnow().date()
    counts = {"status_changes": 0, "alerts": 0, "escalations": 0}
    with SessionLocal() as session:
        s = app_settings.load(session)
        followed = set(
            session.scalars(
                select(Instrument.parent_instrument_id).where(
                    Instrument.parent_instrument_id.is_not(None)
                )
            )
        ) | set(session.scalars(select(ReleaseCase.instrument_id)))
        # ponytail: one pass over every live instrument; page by id ranges past ~100k rows
        live = session.scalars(
            select(Instrument).where(
                Instrument.decision_status == DecisionStatus.ACCEPTED,
                Instrument.lifecycle_status.in_(TRACKED),
            )
        )
        for inst in live:
            new = lifecycle.status_for(inst.maturity_date, today, s.expiring_within_days)
            if new != inst.lifecycle_status:
                audit.write(
                    session,
                    actor_id=None,
                    action="lifecycle.status",
                    entity="instrument",
                    entity_id=inst.id,
                    old={"lifecycle_status": inst.lifecycle_status},
                    new={"lifecycle_status": new, "as_of": today},
                )
                inst.lifecycle_status = new
                counts["status_changes"] += 1
            if inst.maturity_date is None:
                continue
            specs = lifecycle.follow_up_alerts(
                inst.maturity_date,
                today,
                s.renewal_window_days,
                s.unclaimed_after_days,
                inst.id in followed,
            )
            current = lifecycle.maturity_alert(inst.maturity_date, today, s.alert_windows_days)
            if current is not None:
                specs.append(current)
                # Older windows are superseded by the newest one.
                for a in session.scalars(
                    select(Alert).where(
                        Alert.instrument_id == inst.id,
                        Alert.kind.startswith(lifecycle.MATURITY_PREFIX),
                        Alert.kind != current.kind,
                        Alert.status == AlertStatus.OPEN,
                    )
                ):
                    a.status = AlertStatus.RESOLVED
            if inst.id in followed:
                _resolve(session, inst.id, ["renewal_due", "unclaimed"])
            for spec in specs:
                if _raise_alert(session, inst.id, spec):
                    counts["alerts"] += 1

        # Renewed, released or closed instruments need no more maturity follow-up.
        for a in session.scalars(
            select(Alert)
            .join(Instrument, Instrument.id == Alert.instrument_id)
            .where(Alert.status != AlertStatus.RESOLVED, Instrument.lifecycle_status.in_(SETTLED))
        ):
            if not a.kind.startswith("bank_"):
                a.status = AlertStatus.RESOLVED

        for a in session.scalars(select(Alert).where(Alert.status == AlertStatus.OPEN)):
            level = lifecycle.escalation_level(a.due_date, today, s.escalate_after_days)
            if level > a.level:
                a.level = level
                counts["escalations"] += 1
        audit.write(
            session,
            actor_id=None,
            action="lifecycle.sweep",
            entity="system",
            entity_id="lifecycle",
            new={**counts, "as_of": today},
        )
        session.commit()
    return counts


# ---------- SimBank status ----------


def bank_status_sweep() -> int:
    """Queue a signed status check for every live simulated FD."""
    with SessionLocal() as session:
        if not app_settings.load(session).bank_status_sweep:
            return 0
        ids = list(
            session.scalars(
                select(Instrument.id).where(
                    Instrument.simbank_fd_number.is_not(None),
                    Instrument.decision_status == DecisionStatus.ACCEPTED,
                    Instrument.lifecycle_status.in_(TRACKED),
                )
            )
        )
        for iid in ids:
            enqueue(session, "bank_status", {"instrument_id": iid})
        session.commit()
    return len(ids)


def request_bank_status(session: Session, actor: User, instrument_id: int) -> Job:
    inst = get_instrument(session, actor, instrument_id)
    if not inst.simbank_fd_number:
        raise AppError("NOT_SIMULATED", "Only SimBank deposits have a status check", 409)
    job = enqueue(session, "bank_status", {"instrument_id": inst.id})
    audit.write(
        session,
        actor_id=actor.id,
        action="bank_status.requested",
        entity="instrument",
        entity_id=inst.id,
    )
    session.commit()
    return job


def _problems(status: dict[str, Any]) -> list[tuple[str, str]]:
    out = []
    if status.get("closed") or not status.get("active", False):
        out.append(("bank_closed", "Bank says the deposit is closed"))
    if not status.get("lien_active", False):
        out.append(("bank_lien_lost", "Bank says AICTE no longer holds a lien on the deposit"))
    if status.get("facility_taken"):
        out.append(("bank_facility_taken", "Bank says a loan was taken against the deposit"))
    return out


def bank_status(instrument_id: int) -> None:
    bank_id = get_settings().simbank_bank_id
    with SessionLocal() as session:
        inst = session.get(Instrument, instrument_id)
        if inst is None or not inst.simbank_fd_number:
            return
        fd_number = inst.simbank_fd_number
        keys = {
            k.key_id: public_key_from_b64(k.public_key)
            for k in session.scalars(
                select(TrustedKey).where(
                    TrustedKey.bank_id == bank_id, TrustedKey.revoked_at.is_(None)
                )
            )
        }

    raw = simbank.fetch_status(fd_number)  # network call outside any transaction
    try:
        status = verify(raw, keys) if raw is not None else None
    except SealError:
        status = None
    if status is not None and (
        status.get("fd_number") != fd_number or status.get("bank_id") != bank_id
    ):
        status = None

    with SessionLocal() as session:
        inst = session.get(Instrument, instrument_id)
        if inst is None:
            return
        old = inst.confirmation_status
        problems = [("bank_unverified", "Could not confirm the deposit with the bank")]
        if status is not None:
            problems = _problems(status)
        as_of = date.fromisoformat(str(status["as_of"])[:10]) if status else utcnow().date()
        session.add(
            BankConfirmation(
                instrument_id=inst.id,
                status="confirmed" if not problems else "discrepancy",
                source="simulator",
                channel="simulator",
                reply_from=bank_id,
                reply_date=as_of,
                scope="signed status: active, lien, facility",
                as_of_date=as_of,
            )
        )
        if not problems:
            if old != ConfirmationStatus.DISCREPANCY:
                inst.confirmation_status = ConfirmationStatus.CONFIRMED_SIMULATOR
        else:
            inst.confirmation_status = ConfirmationStatus.DISCREPANCY
            for kind, message in problems:
                _raise_alert(
                    session,
                    inst.id,
                    lifecycle.AlertSpec(kind, as_of, Severity.CRITICAL, message),
                )
        audit.write(
            session,
            actor_id=None,
            action="bank_status.check",
            entity="instrument",
            entity_id=inst.id,
            old={"confirmation_status": old},
            new={
                "confirmation_status": inst.confirmation_status,
                "status": status,
                "problems": [k for k, _ in problems],
            },
        )
        session.commit()


# ---------- alert centre and dashboard ----------


def list_alerts(
    session: Session,
    actor: User,
    page: PageParams,
    status: str | None,
    severity: str | None,
    kind: str | None,
) -> tuple[list[Alert], int]:
    stmt = scope_institution(
        select(Alert).join(Instrument, Instrument.id == Alert.instrument_id),
        actor,
        Instrument.institution_id,
    )
    if status:
        stmt = stmt.where(Alert.status == status)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if kind:
        stmt = stmt.where(Alert.kind == kind)
    return paginate(session, stmt.order_by(Alert.due_date, Alert.id), page)


def ack_alert(session: Session, actor: User, alert_id: int, reason: str) -> Alert:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise not_found("Alert")
    get_instrument(session, actor, alert.instrument_id)  # scope check
    if alert.status == AlertStatus.OPEN:
        alert.status, alert.acked_by, alert.acked_at = AlertStatus.ACKED, actor.id, utcnow()
    audit.write(
        session,
        actor_id=actor.id,
        action="alert.ack",
        entity="alert",
        entity_id=alert.id,
        new={"status": alert.status},
        reason=reason,
    )
    session.commit()
    return alert


def dashboard_counts(session: Session, actor: User) -> dict[str, int]:
    def count(*where: Any) -> int:
        stmt = scope_institution(
            select(func.count()).select_from(Instrument), actor, Instrument.institution_id
        )
        return int(session.scalar(stmt.where(*where)) or 0)

    counts = {
        str(status): count(Instrument.lifecycle_status == status) for status in LifecycleStatus
    }
    counts["pending"] = count(Instrument.decision_status == DecisionStatus.UNDECIDED)
    # Not yet accepted, so no lifecycle status yet: still being checked by AICTE.
    counts["in_review"] = count(
        Instrument.lifecycle_status.is_(None),
        Instrument.decision_status.not_in([DecisionStatus.REJECTED, DecisionStatus.RETURNED]),
    )
    counts["returned"] = count(Instrument.decision_status == DecisionStatus.RETURNED)
    counts["discrepancy"] = count(Instrument.confirmation_status == ConfirmationStatus.DISCREPANCY)
    open_alerts = scope_institution(
        select(func.count())
        .select_from(Alert)
        .join(Instrument, Instrument.id == Alert.instrument_id)
        .where(Alert.status == AlertStatus.OPEN),
        actor,
        Instrument.institution_id,
    )
    counts["open_alerts"] = int(session.scalar(open_alerts) or 0)
    return counts
