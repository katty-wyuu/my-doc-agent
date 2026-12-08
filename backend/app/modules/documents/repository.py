import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import Document
from app.modules.documents.schemas import DocumentUpdate, plain_text


async def list_owned(db: AsyncSession, owner_id: uuid.UUID):
    return (
        await db.scalars(
            select(Document)
            .where(Document.owner_id == owner_id)
            .order_by(Document.updated_at.desc())
        )
    ).all()


async def owned(db: AsyncSession, document_id: uuid.UUID, owner_id: uuid.UUID):
    return await db.scalar(
        select(Document).where(Document.id == document_id, Document.owner_id == owner_id)
    )


async def update_version(db: AsyncSession, document: Document, data: DocumentUpdate):
    result = await db.execute(
        update(Document)
        .where(
            Document.id == document.id,
            Document.owner_id == document.owner_id,
            Document.version == data.version,
        )
        .values(
            title=data.title,
            content=data.content,
            plain_text=plain_text(data.content),
            version=Document.version + 1,
            updated_at=func.now(),
        )
        .returning(Document)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()


async def by_share(db: AsyncSession, digest: str):
    return await db.scalar(select(Document).where(Document.share_digest == digest))
