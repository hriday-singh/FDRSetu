"""Users, institutions, applications, instruments. Money is integer paise, rates are strings."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, utcnow
from app.models.enums import (
    ApplicationType,
    ConfirmationStatus,
    DecisionStatus,
    LandStatus,
    LifecycleStatus,
    Ownership,
    Priority,
    ProcessingStatus,
    ReviewWait,
    Role,
    Route,
    ScreeningStatus,
    check_in,
)


class User(Base):
    __tablename__ = "user"
    __table_args__ = (
        check_in("role", Role),
        CheckConstraint(
            "role <> 'institution' OR institution_id IS NOT NULL", name="institution_user_scoped"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    role: Mapped[str] = mapped_column(String(32))
    unit: Mapped[str | None] = mapped_column(String(64))
    institution_id: Mapped[int | None] = mapped_column(ForeignKey("institution.id"))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RefreshToken(Base):
    __tablename__ = "refresh_token"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    family_id: Mapped[str] = mapped_column(String(36), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Institution(Base):
    __tablename__ = "institution"
    __table_args__ = (
        check_in("ownership", Ownership),
        check_in("land_status", LandStatus),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    permanent_id: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(300))
    trust_name: Mapped[str | None] = mapped_column(String(300))
    address: Mapped[str | None] = mapped_column(Text)
    ownership: Mapped[str] = mapped_column(String(32), default=Ownership.PRIVATE)
    # Concession categories (PENDING rule): north_east, jammu_kashmir, ladakh,
    # aspirational_district, andaman_nicobar, lakshadweep.
    region_category: Mapped[str | None] = mapped_column(String(64))
    women_only: Mapped[bool] = mapped_column(default=False)
    pwd_only: Mapped[bool] = mapped_column(default=False)
    inception_date: Mapped[date | None] = mapped_column(Date)
    land_status: Mapped[str] = mapped_column(String(32), default=LandStatus.OWNED)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Application(Base):
    __tablename__ = "application"
    __table_args__ = (check_in("type", ApplicationType),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institution.id"), index=True)
    academic_year: Mapped[str] = mapped_column(String(7))  # "2026-27"
    type: Mapped[str] = mapped_column(String(32))
    # [{"discipline": "engineering", "level": "ug"}, ...]
    programmes: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="submitted")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Instrument(Base):
    __tablename__ = "instrument"
    __table_args__ = (
        check_in("route", Route),
        check_in("processing_status", ProcessingStatus),
        check_in("screening_status", ScreeningStatus),
        check_in("confirmation_status", ConfirmationStatus),
        check_in("decision_status", DecisionStatus),
        check_in("lifecycle_status", LifecycleStatus, nullable=True),
        check_in("review_priority", Priority, nullable=True),
        check_in("review_wait", ReviewWait, nullable=True),
        CheckConstraint("principal >= 0", name="principal_non_negative"),
        Index("ix_instrument_structured_key", "bank_key", "number_norm"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institution.id"), index=True)
    application_id: Mapped[int | None] = mapped_column(ForeignKey("application.id"), index=True)
    route: Mapped[str] = mapped_column(String(32))
    type: Mapped[str | None] = mapped_column(String(32))  # fdr, term_deposit, dd, rtgs, neft
    bank: Mapped[str | None] = mapped_column(String(200))
    branch: Mapped[str | None] = mapped_column(String(200))
    ifsc: Mapped[str | None] = mapped_column(String(11))
    number: Mapped[str | None] = mapped_column(String(64))  # FDR or transaction number
    # Structured duplicate key: bank code (IFSC prefix or normalised name) + normalised number.
    bank_key: Mapped[str | None] = mapped_column(String(200))
    number_norm: Mapped[str | None] = mapped_column(String(64))
    holders: Mapped[list[str]] = mapped_column(JSON, default=list)
    principal: Mapped[int] = mapped_column(BigInteger)  # paise
    issue_date: Mapped[date | None] = mapped_column(Date)
    maturity_date: Mapped[date | None] = mapped_column(Date, index=True)
    rate: Mapped[str | None] = mapped_column(String(8))  # "7.00"
    maturity_value: Mapped[int | None] = mapped_column(BigInteger)  # paise
    payout: Mapped[str | None] = mapped_column(String(32))
    lien_beneficiary: Mapped[str | None] = mapped_column(String(200))
    lien_amount: Mapped[int | None] = mapped_column(BigInteger)  # paise
    processing_status: Mapped[str] = mapped_column(String(32), default=ProcessingStatus.UPLOADED)
    screening_status: Mapped[str] = mapped_column(String(32), default=ScreeningStatus.PENDING)
    confirmation_status: Mapped[str] = mapped_column(
        String(32), default=ConfirmationStatus.UNCONFIRMED
    )
    decision_status: Mapped[str] = mapped_column(String(32), default=DecisionStatus.UNDECIDED)
    # Review priority from published points, with reasons. Never a fraud percentage.
    review_priority: Mapped[str | None] = mapped_column(String(16), index=True)
    priority_reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    # Why an undecided case is parked: waiting for the checker or for a bank reply.
    review_wait: Mapped[str | None] = mapped_column(String(16))
    # Null until a reviewer accepts the instrument.
    lifecycle_status: Mapped[str | None] = mapped_column(String(32), index=True)
    parent_instrument_id: Mapped[int | None] = mapped_column(ForeignKey("instrument.id"))
    renewal_reason: Mapped[str | None] = mapped_column(Text)
    simbank_fd_number: Mapped[str | None] = mapped_column(String(64))
    submitted_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    def typed_fields(self) -> dict[str, Any]:
        """Values the institution typed, keyed like field_extract.field_name."""
        return {
            "bank": self.bank,
            "branch": self.branch,
            "ifsc": self.ifsc,
            "number": self.number,
            "holders": self.holders,
            "principal": self.principal,
            "issue_date": self.issue_date,
            "maturity_date": self.maturity_date,
            "rate": self.rate,
            "maturity_value": self.maturity_value,
            "payout": self.payout,
            "lien_beneficiary": self.lien_beneficiary,
            "lien_amount": self.lien_amount,
        }
