"""Release, alerts, rules, audit log and the job queue."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    DDL,
    JSON,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, utcnow
from app.models.enums import (
    AlertStatus,
    ClearanceOutcome,
    Decision,
    DecisionState,
    JobStatus,
    ReleaseStatus,
    RuleStatus,
    Severity,
    check_in,
)


class CaseNote(Base):
    __tablename__ = "case_note"

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    kind: Mapped[str] = mapped_column(String(32), default="note")  # note, recommendation
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CaseDecision(Base):
    """A reviewer decision. High-risk acceptance waits for a different person to approve."""

    __tablename__ = "case_decision"
    __table_args__ = (
        check_in("decision", Decision),
        check_in("state", DecisionState),
        CheckConstraint(
            "approved_by IS NULL OR approved_by <> decided_by", name="checker_not_maker"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    decision: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(Text)
    priority: Mapped[str | None] = mapped_column(String(16))  # at decision time
    state: Mapped[str] = mapped_column(String(32))
    decided_by: Mapped[int] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approver_reason: Mapped[str | None] = mapped_column(Text)


class ReleaseCase(Base):
    __tablename__ = "release_case"
    __table_args__ = (
        # Maker-checker, enforced by the database as well as the service.
        CheckConstraint(
            "approved_by IS NULL OR approved_by <> prepared_by", name="checker_not_maker"
        ),
        check_in("status", ReleaseStatus),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    status: Mapped[str] = mapped_column(String(32))
    reason: Mapped[str | None] = mapped_column(Text)
    embezzlement_matter: Mapped[bool] = mapped_column(default=False)
    declarations: Mapped[dict[str, bool]] = mapped_column(JSON, default=dict)
    precheck_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    requested_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    penalty_amount: Mapped[int | None] = mapped_column(BigInteger)  # paise
    balance_amount: Mapped[int | None] = mapped_column(BigInteger)  # paise
    prepared_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clearance_hash: Mapped[str | None] = mapped_column(String(64))
    instruction_id: Mapped[str | None] = mapped_column(String(64))
    instruction_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)  # as signed and sent
    ack_status: Mapped[str | None] = mapped_column(String(32))  # accepted, refused
    ack_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)  # bank reply, signature checked
    refusal_reason: Mapped[str | None] = mapped_column(Text)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Clearance(Base):
    __tablename__ = "clearance"
    __table_args__ = (
        Index("uq_clearance_case_unit", "release_case_id", "unit", unique=True),
        check_in("outcome", ClearanceOutcome),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    release_case_id: Mapped[int] = mapped_column(ForeignKey("release_case.id"), index=True)
    unit: Mapped[str] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(32))
    remarks: Mapped[str | None] = mapped_column(Text)
    evidence_document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))
    signed_by: Mapped[int] = mapped_column(ForeignKey("user.id"))
    signed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OrderRecord(Base):
    __tablename__ = "order_record"

    id: Mapped[int] = mapped_column(primary_key=True)
    release_case_id: Mapped[int] = mapped_column(ForeignKey("release_case.id"), index=True)
    type: Mapped[str] = mapped_column(String(32))  # noc, sanction
    reference: Mapped[str] = mapped_column(String(128))
    date: Mapped[date] = mapped_column(Date)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))


class Alert(Base):
    __tablename__ = "alert"
    __table_args__ = (
        Index("ix_alert_status_due", "status", "due_date"),
        # One alert per instrument and kind, so the daily sweep is idempotent.
        Index("uq_alert_instrument_kind", "instrument_id", "kind", unique=True),
        check_in("status", AlertStatus),
        check_in("severity", Severity),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    kind: Mapped[str] = mapped_column(String(64))
    due_date: Mapped[date] = mapped_column(Date)
    level: Mapped[int] = mapped_column(default=1)  # escalation level 1..3
    status: Mapped[str] = mapped_column(String(32), default=AlertStatus.OPEN)
    severity: Mapped[str] = mapped_column(String(16), default=Severity.MEDIUM)
    message: Mapped[str] = mapped_column(Text, default="")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acked_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    acked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Setting(Base):
    """Admin-editable settings (alert windows, escalation days). Defaults live in code."""

    __tablename__ = "setting"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_json: Mapped[Any] = mapped_column(JSON)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LabRun(Base):
    """One Test Lab run: the pytest suites, parsed from JUnit XML."""

    __tablename__ = "lab_run"
    __table_args__ = (check_in("status", JobStatus),)

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.QUEUED)
    started_by: Mapped[int] = mapped_column(ForeignKey("user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suites_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    error: Mapped[str | None] = mapped_column(Text)


class Rule(Base):
    """Mirror of app/rules/*.json. JSON holds the parameters; this row holds the live status."""

    __tablename__ = "rule"
    __table_args__ = (check_in("status", RuleStatus),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column()
    edition: Mapped[str] = mapped_column(String(64))
    amendment: Mapped[str | None] = mapped_column(String(200))
    effective_year: Mapped[str | None] = mapped_column(String(64))
    source_clause: Mapped[str] = mapped_column(String(128))
    source_page: Mapped[int | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(16))
    params_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    status_changed_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    status_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    """Append-only and hash-chained. Triggers below reject UPDATE and DELETE."""

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_log_entity", "entity", "entity_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"))  # None = system/worker
    action: Mapped[str] = mapped_column(String(64))
    entity: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[str] = mapped_column(String(64))
    old_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    new_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    reason: Mapped[str | None] = mapped_column(Text)
    rule_version: Mapped[str | None] = mapped_column(String(200))
    # UNIQUE prev_hash: two writers racing on the same tip cannot both commit, so the chain
    # can never fork.
    prev_hash: Mapped[str] = mapped_column(String(64), unique=True)
    hash: Mapped[str] = mapped_column(String(64), unique=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


AUDIT_TRIGGERS = (
    "CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_log "
    "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END",
    "CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log "
    "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END",
)
for _sql in AUDIT_TRIGGERS:
    event.listen(AuditLog.__table__, "after_create", DDL(_sql).execute_if(dialect="sqlite"))


class Job(Base):
    __tablename__ = "job"
    __table_args__ = (
        check_in("status", JobStatus),
        Index("ix_job_status_run_after", "status", "run_after"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(64))
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.QUEUED)
    attempts: Mapped[int] = mapped_column(default=0)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
