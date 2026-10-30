"""Documents and everything the pipeline writes about them."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, utcnow
from app.models.enums import (
    DocKind,
    DocStatus,
    OwnerType,
    ReviewStatus,
    SealResult,
    Severity,
    check_in,
)


class Document(Base):
    __tablename__ = "document"
    __table_args__ = (
        check_in("owner_type", OwnerType),
        check_in("kind", DocKind),
        check_in("detected_kind", DocKind, nullable=True),
        check_in("processing_status", DocStatus),
        Index("ix_document_owner", "owner_type", "owner_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_type: Mapped[str] = mapped_column(String(32))
    owner_id: Mapped[int] = mapped_column()
    kind: Mapped[str] = mapped_column(String(32))  # what the uploader said it is
    detected_kind: Mapped[str | None] = mapped_column(String(32))
    kind_score: Mapped[float | None] = mapped_column(Float)
    filename: Mapped[str] = mapped_column(String(255))  # display only, never used as a path
    content_type: Mapped[str] = mapped_column(String(64))
    size: Mapped[int] = mapped_column()
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    pages: Mapped[int] = mapped_column()
    vault_id: Mapped[str] = mapped_column(String(36), unique=True)
    version: Mapped[int] = mapped_column(default=1)
    processing_status: Mapped[str] = mapped_column(String(32), default=DocStatus.QUEUED)
    error: Mapped[str | None] = mapped_column(Text)
    text: Mapped[str | None] = mapped_column(Text)  # extracted text, untrusted data
    phash: Mapped[str | None] = mapped_column(String(32))
    qr_token: Mapped[str | None] = mapped_column(String(512))
    # PDF context notes, never proof: producer, dates, signatures.
    pdf_meta: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("user.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FieldExtract(Base):
    __tablename__ = "field_extract"
    __table_args__ = (
        check_in("review_status", ReviewStatus),
        UniqueConstraint("document_id", "field_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document.id"), index=True)
    field_name: Mapped[str] = mapped_column(String(64))
    raw_text: Mapped[str | None] = mapped_column(Text)
    normalised: Mapped[str | None] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column()
    box: Mapped[list[float] | None] = mapped_column(JSON)  # [x0, y0, x1, y1] in page points
    confidence: Mapped[float] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(32))  # text_layer, ocr, qr, *_fallback
    review_status: Mapped[str] = mapped_column(String(32), default=ReviewStatus.OK)
    corrected_value: Mapped[str | None] = mapped_column(Text)
    corrected_by: Mapped[int | None] = mapped_column(ForeignKey("user.id"))
    corrected_reason: Mapped[str | None] = mapped_column(Text)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def value(self) -> str | None:
        """The value checks use: the correction if one exists, else the extracted one."""
        return self.corrected_value if self.corrected_value is not None else self.normalised


class CheckResult(Base):
    __tablename__ = "check_result"
    __table_args__ = (check_in("severity", Severity),)

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    stage: Mapped[str] = mapped_column(String(32))
    rule_id: Mapped[str] = mapped_column(String(64))
    rule_version: Mapped[str] = mapped_column(String(64))
    outcome: Mapped[str] = mapped_column(String(32))
    severity: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LetterResult(Base):
    __tablename__ = "letter_result"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document.id"), index=True)
    clause_id: Mapped[str] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(32))  # present, absent, conditional, ...
    quoted_text: Mapped[str | None] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column()
    rule_hit: Mapped[str | None] = mapped_column(String(128))


class SealCheck(Base):
    __tablename__ = "seal_check"
    __table_args__ = (check_in("result", SealResult),)

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))
    cert_id: Mapped[str | None] = mapped_column(String(64))
    result: Mapped[str] = mapped_column(String(32))
    differences_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BankConfirmation(Base):
    __tablename__ = "bank_confirmation"

    id: Mapped[int] = mapped_column(primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), index=True)
    status: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32))  # simulator, manual
    channel: Mapped[str | None] = mapped_column(String(32))  # email, letter, portal, simulator
    request_ref: Mapped[str | None] = mapped_column(String(64))
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("bank_contact.id"))
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply_from: Mapped[str | None] = mapped_column(String(200))
    reply_domain: Mapped[str | None] = mapped_column(String(200))
    reply_date: Mapped[date | None] = mapped_column(Date)
    evidence_document_id: Mapped[int | None] = mapped_column(ForeignKey("document.id"))
    scope: Mapped[str | None] = mapped_column(Text)
    as_of_date: Mapped[date | None] = mapped_column(Date)


class TrustedKey(Base):
    __tablename__ = "trusted_key"
    __table_args__ = (UniqueConstraint("bank_id", "key_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bank_id: Mapped[str] = mapped_column(String(64))
    key_id: Mapped[str] = mapped_column(String(64))
    public_key: Mapped[str] = mapped_column(String(128))  # raw Ed25519, base64
    added_by: Mapped[int] = mapped_column(ForeignKey("user.id"))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BankContact(Base):
    __tablename__ = "bank_contact"

    id: Mapped[int] = mapped_column(primary_key=True)
    bank: Mapped[str] = mapped_column(String(200))
    office: Mapped[str | None] = mapped_column(String(200))
    officer: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(32))
    official_domain: Mapped[str | None] = mapped_column(String(200))
