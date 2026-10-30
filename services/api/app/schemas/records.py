from datetime import date, datetime
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.models.enums import (
    ApplicationType,
    ConfirmationStatus,
    DecisionStatus,
    LandStatus,
    LifecycleStatus,
    Ownership,
    ProcessingStatus,
    Route,
)
from app.schemas import Schema

Discipline = Literal[
    "engineering",
    "planning",
    "applied_arts",
    "design",
    "hmct",
    "computer_applications",
    "management",
]
Level = Literal["diploma", "ug", "pg"]
RegionCategory = Literal[
    "north_east",
    "jammu_kashmir",
    "ladakh",
    "aspirational_district",
    "andaman_nicobar",
    "lakshadweep",
]

Text200 = Field(default=None, max_length=200)


class InstitutionIn(BaseModel):
    permanent_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=300)
    trust_name: str | None = Field(default=None, max_length=300)
    address: str | None = Field(default=None, max_length=2000)
    ownership: Ownership = Ownership.PRIVATE
    region_category: RegionCategory | None = None
    women_only: bool = False
    pwd_only: bool = False
    inception_date: date | None = None
    land_status: LandStatus = LandStatus.OWNED


class InstitutionOut(Schema):
    id: int
    permanent_id: str
    name: str
    trust_name: str | None
    address: str | None
    ownership: str
    region_category: str | None
    women_only: bool
    pwd_only: bool
    inception_date: date | None
    land_status: str


class Programme(BaseModel):
    discipline: Discipline
    level: Level


class ApplicationIn(BaseModel):
    institution_id: int | None = None  # institution users: always their own
    academic_year: str = Field(pattern=r"^\d{4}-\d{2}$")
    type: ApplicationType
    programmes: list[Programme] = Field(min_length=1, max_length=50)


class ApplicationOut(Schema):
    id: int
    institution_id: int
    academic_year: str
    type: str
    programmes: list[Programme]
    status: str
    created_at: datetime


class InstrumentIn(BaseModel):
    institution_id: int | None = None  # institution users: always their own
    application_id: int | None = None
    route: Route
    type: str | None = Field(default=None, max_length=32)
    bank: str | None = Text200
    branch: str | None = Text200
    ifsc: str | None = Field(default=None, pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    number: str | None = Field(default=None, max_length=64)
    holders: list[str] = Field(default_factory=list, max_length=10)
    principal: int = Field(ge=0, description="paise")
    issue_date: date | None = None
    maturity_date: date | None = None
    rate: str | None = Field(default=None, pattern=r"^\d{1,2}\.\d{2}$")
    maturity_value: int | None = Field(default=None, ge=0, description="paise")
    payout: str | None = Field(default=None, max_length=32)
    lien_beneficiary: str | None = Text200
    lien_amount: int | None = Field(default=None, ge=0, description="paise")

    @model_validator(mode="after")
    def route_fields(self) -> Self:
        # Never reject a record only because it has no FDR number; online payments differ.
        if self.route is Route.ONLINE_PAYMENT:
            if not self.number or not self.issue_date:
                raise ValueError("online payment needs transaction number and payment date")
        elif not self.bank or not self.issue_date or not self.maturity_date:
            raise ValueError("FDR or RPGF record needs bank, issue date and maturity date")
        if self.issue_date and self.maturity_date and self.maturity_date <= self.issue_date:
            raise ValueError("maturity date must be after issue date")
        return self


class RenewalIn(InstrumentIn):
    reason: str = Field(min_length=3, max_length=2000)


class InstrumentOut(Schema):
    id: int
    institution_id: int
    application_id: int | None
    route: str
    type: str | None
    bank: str | None
    branch: str | None
    ifsc: str | None
    number: str | None
    holders: list[str]
    principal: int
    issue_date: date | None
    maturity_date: date | None
    rate: str | None
    maturity_value: int | None
    payout: str | None
    lien_beneficiary: str | None
    lien_amount: int | None
    processing_status: str
    screening_status: str
    confirmation_status: str
    decision_status: str
    lifecycle_status: str | None
    review_priority: str | None
    priority_reasons: list[dict[str, Any]]
    review_wait: str | None
    parent_instrument_id: int | None
    renewal_reason: str | None
    simbank_fd_number: str | None
    created_at: datetime


class InstrumentFilters(BaseModel):
    institution_id: int | None = None
    application_id: int | None = None
    bank: str | None = Field(default=None, max_length=200)
    number: str | None = Field(default=None, max_length=64)
    route: Route | None = None
    lifecycle_status: LifecycleStatus | None = None
    processing_status: ProcessingStatus | None = None
    confirmation_status: ConfirmationStatus | None = None
    decision_status: DecisionStatus | None = None
    min_principal: int | None = Field(default=None, ge=0)
    max_principal: int | None = Field(default=None, ge=0)
    maturity_from: date | None = None
    maturity_to: date | None = None
