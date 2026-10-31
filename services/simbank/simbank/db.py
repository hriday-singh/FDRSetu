from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from simbank.config import get_settings

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


class FD(Base):
    __tablename__ = "fd"

    id: Mapped[int] = mapped_column(primary_key=True)
    fd_number: Mapped[str] = mapped_column(String(32), unique=True)
    holder_names: Mapped[list[str]] = mapped_column(JSON)
    principal: Mapped[int] = mapped_column(BigInteger)  # paise
    rate: Mapped[str] = mapped_column(String(8))
    issue_date: Mapped[date] = mapped_column(Date)
    maturity_date: Mapped[date] = mapped_column(Date)
    maturity_value: Mapped[int] = mapped_column(BigInteger)
    payout: Mapped[str] = mapped_column(String(32))
    branch: Mapped[str] = mapped_column(String(200))
    ifsc: Mapped[str] = mapped_column(String(11))
    lien_beneficiary: Mapped[str] = mapped_column(String(200))
    lien_amount: Mapped[int] = mapped_column(BigInteger)
    lien_active: Mapped[bool] = mapped_column(default=True)
    facility_taken: Mapped[bool] = mapped_column(default=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Certificate(Base):
    __tablename__ = "certificate"

    cert_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    fd_id: Mapped[int] = mapped_column(ForeignKey("fd.id"), index=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON)  # the signed certificate
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Event(Base):
    __tablename__ = "event"

    id: Mapped[int] = mapped_column(primary_key=True)
    fd_id: Mapped[int] = mapped_column(ForeignKey("fd.id"), index=True)
    kind: Mapped[str] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TrustedKey(Base):
    """Public keys of beneficiaries allowed to sign release instructions (AICTE)."""

    __tablename__ = "trusted_key"

    key_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64))
    public_key: Mapped[str] = mapped_column(String(128))  # raw Ed25519, base64
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UsedNonce(Base):
    """Every nonce from a correctly signed instruction, so a replay is refused."""

    __tablename__ = "used_nonce"

    nonce: Mapped[str] = mapped_column(String(64), primary_key=True)
    instruction_id: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class InstructionLog(Base):
    __tablename__ = "instruction_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    instruction_id: Mapped[str | None] = mapped_column(String(64))
    fd_number: Mapped[str | None] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(16))  # accepted, refused
    reason: Mapped[str | None] = mapped_column(Text)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    reply_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def _pragmas(dbapi_conn: Any, _record: Any) -> None:
    cur = dbapi_conn.cursor()
    for pragma in (
        "journal_mode = WAL",
        "foreign_keys = ON",
        "busy_timeout = 5000",
        "synchronous = NORMAL",
    ):
        cur.execute(f"PRAGMA {pragma}")
    cur.close()


engine = create_engine(get_settings().database_url, connect_args={"check_same_thread": False})
event.listen(engine, "connect", _pragmas)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
