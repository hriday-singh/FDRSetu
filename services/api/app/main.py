import uuid
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import get_settings
from app.db import SessionLocal
from app.errors import install_handlers
from app.log import request_id_var, setup_logging
from app.ratelimit import limiter
from app.routers import admin, auth, cases, documents, lifecycle, records, release, reports


def create_app() -> FastAPI:
    settings = get_settings()
    if not settings.jwt_secret or len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be set (32+ characters)")
    setup_logging(settings.log_level)

    app = FastAPI(title="FDR Setu API", version="0.1.0")
    install_handlers(app)
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        rid = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex
        token = request_id_var.set(rid)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = rid
        return response

    api = APIRouter(prefix="/api/v1")
    for module in (auth, records, documents, cases, lifecycle, release, reports, admin):
        api.include_router(module.router)

    @api.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        return {"status": "ok"}

    app.include_router(api)
    return app


app = create_app()
