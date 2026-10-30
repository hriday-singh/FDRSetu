from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.enums import ClearanceOutcome
from app.schemas import Schema
from app.schemas.documents import DocumentOut
from app.schemas.records import InstrumentOut


class ReleaseIn(BaseModel):
    instrument_id: int
    # Required for a premature release; checked in the pre-checks.
    reason: str | None = Field(default=None, max_length=2000)
    embezzlement_matter: bool
    declarations: dict[str, bool] = Field(default_factory=dict, max_length=20)


class ClearanceIn(BaseModel):
    unit: str = Field(min_length=1, max_length=64)
    outcome: ClearanceOutcome
    remarks: str | None = Field(default=None, max_length=2000)
    evidence_document_id: int | None = None


class OrderIn(BaseModel):
    type: Literal["noc", "sanction"]
    reference: str = Field(min_length=1, max_length=128)
    date: date
    document_id: int | None = None


class ReleaseOut(Schema):
    id: int
    instrument_id: int
    status: str
    reason: str | None
    embezzlement_matter: bool
    declarations: dict[str, bool]
    precheck_json: list[dict[str, Any]]
    penalty_amount: int | None
    balance_amount: int | None
    requested_by: int | None
    prepared_by: int | None
    approved_by: int | None
    approved_at: datetime | None
    clearance_hash: str | None
    instruction_id: str | None
    ack_status: str | None
    refusal_reason: str | None
    closed_at: datetime | None
    created_at: datetime


class ClearanceOut(Schema):
    id: int
    unit: str
    outcome: str
    remarks: str | None
    evidence_document_id: int | None
    signed_by: int
    signed_at: datetime


class OrderOut(Schema):
    id: int
    type: str
    reference: str
    date: date
    document_id: int | None


class ReleaseDetailOut(BaseModel):
    case: ReleaseOut
    instrument: InstrumentOut
    clearances: list[ClearanceOut]
    orders: list[OrderOut]
    documents: list[DocumentOut]
    required_units: list[str]
    order_type: str
    instruction: dict[str, Any] | None
    ack: dict[str, Any] | None


class ReplayOut(BaseModel):
    status: str
    reason: str | None = None
