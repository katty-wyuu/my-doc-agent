import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import current_user
from app.modules.auth.models import User
from app.modules.documents import repository, service
from app.modules.documents.schemas import (
    DocumentCreate,
    DocumentOut,
    DocumentSummary,
    DocumentUpdate,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[DocumentSummary])
async def listing(db: AsyncSession = Depends(get_db), user: User = Depends(current_user)):
    return await repository.list_owned(db, user.id)


@router.post("", response_model=DocumentOut, status_code=201)
async def create(
    data: DocumentCreate, db: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    return await service.create(db, user.id, data.title)


@router.get("/{document_id}", response_model=DocumentOut)
async def read(
    document_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    return await service.require_owned(db, document_id, user.id)


@router.patch("/{document_id}", response_model=DocumentOut)
async def save(
    document_id: uuid.UUID,
    data: DocumentUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    document = await service.require_owned(db, document_id, user.id)
    return await service.save(db, document, data)


@router.delete("/{document_id}", status_code=204)
async def remove(
    document_id: uuid.UUID, db: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    document = await service.require_owned(db, document_id, user.id)
    await db.delete(document)
    await db.commit()
