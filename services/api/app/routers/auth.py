from fastapi import APIRouter, Cookie, Request, Response

from app.config import get_settings
from app.deps import CurrentUser, DbSession
from app.ratelimit import limiter
from app.schemas.auth import LoginIn, TokenOut, UserOut
from app.services import auth as service
from app.services.auth import Tokens

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE = "refresh_token"
COOKIE_PATH = "/api/v1/auth"


def _respond(response: Response, tokens: Tokens) -> TokenOut:
    settings = get_settings()
    response.set_cookie(
        COOKIE,
        tokens.refresh_token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )
    return TokenOut(access_token=tokens.access_token, user=UserOut.model_validate(tokens.user))


@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, response: Response, body: LoginIn, session: DbSession) -> TokenOut:
    return _respond(response, service.login(session, body.email, body.password))


@router.post("/refresh")
@limiter.limit("30/minute")
def refresh(
    request: Request,
    response: Response,
    session: DbSession,
    refresh_token: str | None = Cookie(default=None),
) -> TokenOut:
    return _respond(response, service.refresh(session, refresh_token))


@router.post("/logout", status_code=204)
def logout(
    response: Response, session: DbSession, refresh_token: str | None = Cookie(default=None)
) -> None:
    service.logout(session, refresh_token)
    response.delete_cookie(COOKIE, path=COOKIE_PATH)


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
