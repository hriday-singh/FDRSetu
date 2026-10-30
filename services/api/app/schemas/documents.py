from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas import Schema
from app.schemas.records import InstrumentOut
from app.schemas.review import AlertOut, ConfirmationOut, DecisionOut, LetterResultOut, NoteOut


class DocumentOut(Schema):
    id: int
    owner_type: str
    owner_id: int
    kind: str
    detected_kind: str | None
    kind_score: float | None
    filename: str
    content_type: str
    size: int
    sha256: str
    pages: int
    version: int
    processing_status: str
    error: str | None
    qr_token: str | None
    pdf_meta: dict[str, Any] | None
    uploaded_by: int
    uploaded_at: datetime


class UploadOut(BaseModel):
    document: DocumentOut
    duplicate_of: list[int]


class FieldExtractOut(Schema):
    id: int
    document_id: int
    field_name: str
    raw_text: str | None
    normalised: str | None
    page: int | None
    box: list[float] | None
    confidence: float
    method: str
    review_status: str
    corrected_value: str | None
    corrected_by: int | None
    corrected_reason: str | None
    corrected_at: datetime | None
    value: str | None


class CheckResultOut(Schema):
    id: int
    stage: str
    rule_id: str
    rule_version: str
    outcome: str
    severity: str
    message: str
    evidence_json: dict[str, Any]
    created_at: datetime


class SealCheckOut(Schema):
    id: int
    document_id: int | None
    cert_id: str | None
    result: str
    differences_json: list[dict[str, Any]]
    checked_at: datetime


class CaseOut(BaseModel):
    instrument: InstrumentOut
    documents: list[DocumentOut]
    fields: list[FieldExtractOut]
    checks: list[CheckResultOut]
    seal_checks: list[SealCheckOut]
    letter_results: list[LetterResultOut]
    notes: list[NoteOut]
    decisions: list[DecisionOut]
    confirmations: list[ConfirmationOut]
    alerts: list[AlertOut]


class CorrectionIn(BaseModel):
    document_id: int
    value: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=3, max_length=2000)


class JobsQueuedOut(BaseModel):
    job_ids: list[int]
