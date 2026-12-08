import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import current_user, digest_token
from app.infrastructure.files import upload
from app.modules.auth.models import User
from app.modules.documents import repository, service
from app.modules.documents.models import FileRecord
from app.modules.documents.schemas import DocumentOut

router = APIRouter(tags=["sharing", "files"])


@router.post("/documents/{document_id}/share")
async def share(
    document_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    document = await service.require_owned(db, document_id, user.id)
    token = secrets.token_urlsafe(32)
    document.share_digest = digest_token(token)
    await db.commit()
    return {"token": token, "path": f"/share/{token}"}


@router.delete("/documents/{document_id}/share", status_code=204)
async def revoke(
    document_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    document = await service.require_owned(db, document_id, user.id)
    document.share_digest = None
    await db.commit()


@router.get("/shares/{token}", response_model=DocumentOut)
async def public_document(token: str, db: AsyncSession = Depends(get_db)):
    document = await repository.by_share(db, digest_token(token))
    if document is None:
        raise HTTPException(404, "分享不存在或已撤销")
    return document


@router.post("/documents/{document_id}/files", status_code=201)
async def upload_image(
    document_id: uuid.UUID,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    await service.require_owned(db, document_id, user.id)
    return await upload(db, document_id, file)


@router.get("/files/{file_id}")
async def download(
    file_id: uuid.UUID,
    request: Request,
    share: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(FileRecord, file_id)
    if record is None:
        raise HTTPException(404, "图片不存在")
    if share:
        document = await repository.by_share(db, digest_token(share))
        if document is None or document.id != record.document_id:
            raise HTTPException(404, "图片不存在")
    else:
        user = await current_user(request, db)
        await service.require_owned(db, record.document_id, user.id)
    path = settings.upload_dir / str(file_id)
    if not path.is_file():
        raise HTTPException(404, "图片文件不存在")
    return FileResponse(
        path,
        media_type=record.media_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )
