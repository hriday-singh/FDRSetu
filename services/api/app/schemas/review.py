from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.enums import Decision
from app.schemas import Schema

Reason = Field(min_length=3, max_length=2000)


class NoteIn(BaseModel):
    kind: Literal["note", "recommendation"] = "note"
    body: str = Field(min_length=1, max_length=5000)


class NoteOut(Schema):
    id: int
    instrument_id: int
    author_id: int
    kind: str
    body: str
    created_at: datetime


class DecisionIn(BaseModel):
    decision: Decision
    reason: str = Reason


class ApproveIn(BaseModel):
    approve: bool
    reason: str = Reason
    # Only for a referred case: what the approving officer decides.
    decision: Decision | None = None


class DecisionOut(Schema):
    id: int
    instrument_id: int
    decision: str
    reason: str
    priority: str | None
    state: str
    decided_by: int
    decided_at: datetime
    approved_by: int | None
    approved_at: datetime | None
    approver_reason: str | None


class LetterResultOut(Schema):
    id: int
    document_id: int
    clause_id: str
    state: str
    quoted_text: str | None
    page: int | None
    rule_hit: str | None


class ConfirmationOut(Schema):
    id: int
    instrument_id: int
    status: str
    source: str
    channel: str | None
    request_ref: str | None
    contact_id: int | None
    requested_at: datetime | None
    reply_from: str | None
    reply_domain: str | None
    reply_date: date | None
    evidence_document_id: int | None
    scope: str | None
    as_of_date: date | None


class AlertOut(Schema):
    id: int
    instrument_id: int
    kind: str
    due_date: date
    level: int
    status: str
    severity: str
    message: str
    acked_by: int | None
    acked_at: datetime | None
    created_at: datetime


class AuditOut(Schema):
    id: int
    actor_id: int | None
    action: str
    entity: str
    entity_id: str
    old_json: Any
    new_json: Any
    reason: str | None
    rule_version: str | None
    hash: str
    at: datetime


class ConfirmationRequestIn(BaseModel):
    contact_id: int | None = None


class ConfirmationReplyIn(BaseModel):
    confirmation_id: int
    outcome: Literal["confirmed", "discrepancy"]
    reply_from: str = Field(max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")
    channel: Literal["email", "letter", "portal"]
    reply_date: date
    as_of_date: date
    scope: str = Field(min_length=3, max_length=2000)
    evidence_document_id: int | None = None
