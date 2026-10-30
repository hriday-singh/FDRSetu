from pydantic import BaseModel, Field

from app.schemas import Schema


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)


class UserOut(Schema):
    id: int
    name: str
    email: str
    role: str
    unit: str | None
    institution_id: int | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - not a secret
    user: UserOut
