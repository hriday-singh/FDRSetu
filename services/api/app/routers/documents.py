from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile

from app.config import get_settings
from app.deps import DbSession, require_role
from app.models import User
from app.models.enums import DocKind, OwnerType, Role
from app.ratelimit import limiter
from app.schemas.documents import DocumentOut, UploadOut
from app.services import documents as service

router = APIRouter(prefix="/documents", tags=["documents"])

AnyUser = Annotated[User, Depends(require_role(*Role))]
Uploader = Annotated[
    User, Depends(require_role(Role.INSTITUTION, Role.SCRUTINY, Role.CLEARANCE, Role.ADMIN))
]


@router.post("", status_code=201)
@limiter.limit("30/minute")
def upload(
    request: Request,
    session: DbSession,
    user: Uploader,
    file: Annotated[UploadFile, File()],
    owner_type: Annotated[OwnerType, Form()],
    owner_id: Annotated[int, Form()],
    kind: Annotated[DocKind, Form()],
) -> UploadOut:
    # Read one byte past the cap so oversize files are rejected without loading them whole.
    data = file.file.read(get_settings().upload_max_mb * 1024 * 1024 + 1)
    doc, duplicates = service.upload(
        session,
        user,
        data=data,
        filename=file.filename or "upload",
        owner_type=owner_type,
        owner_id=owner_id,
        kind=kind,
    )
    return UploadOut(
        document=DocumentOut.model_validate(doc), duplicate_of=[d.id for d in duplicates]
    )


@router.get("/{document_id}")
def get_document(document_id: int, session: DbSession, user: AnyUser) -> DocumentOut:
    return DocumentOut.model_validate(service.get(session, user, document_id))


@router.get("/{document_id}/file")
def get_file(document_id: int, session: DbSession, user: AnyUser) -> Response:
    doc, data = service.file_bytes(session, user, document_id)
    return Response(
        data,
        media_type=doc.content_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(doc.filename)}",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/{document_id}/pages/{page}.png")
def get_page(document_id: int, page: int, session: DbSession, user: AnyUser) -> Response:
    png = service.page_png(session, user, document_id, page)
    return Response(png, media_type="image/png", headers={"Cache-Control": "private, no-store"})
