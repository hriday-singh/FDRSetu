from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import Role, RuleStatus
from app.schemas import Schema


class RuleOut(BaseModel):
    id: str
    name: str
    version: int
    edition: str
    amendment: str | None
    clause: str
    page: int | None
    status: str
    params: dict[str, Any]


class RuleStatusIn(BaseModel):
    status: RuleStatus
    reason: str = Field(min_length=3, max_length=2000)


class TrustedKeyIn(BaseModel):
    bank_id: str = Field(min_length=1, max_length=64)
    key_id: str = Field(min_length=1, max_length=64)
    public_key: str = Field(min_length=40, max_length=128)


class TrustedKeyOut(Schema):
    id: int
    bank_id: str
    key_id: str
    public_key: str
    added_by: int
    added_at: datetime
    revoked_at: datetime | None


class ReasonIn(BaseModel):
    reason: str = Field(min_length=3, max_length=2000)


class BankContactIn(BaseModel):
    bank: str = Field(min_length=1, max_length=200)
    office: str | None = Field(default=None, max_length=200)
    officer: str | None = Field(default=None, max_length=200)
    role: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")
    phone: str | None = Field(default=None, max_length=32)
    official_domain: str | None = Field(
        default=None, max_length=200, pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$"
    )


class BankContactOut(Schema):
    id: int
    bank: str
    office: str | None
    officer: str | None
    role: str | None
    email: str | None
    phone: str | None
    official_domain: str | None


class UserIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(max_length=320, pattern=r"^[^@\s]+@[^@\s]+$")
    role: Role
    unit: str | None = Field(default=None, max_length=64)
    institution_id: int | None = None
    password: str = Field(min_length=12, max_length=200)


class UserOut(Schema):
    id: int
    name: str
    email: str
    role: str
    unit: str | None
    institution_id: int | None
    is_active: bool
    created_at: datetime
