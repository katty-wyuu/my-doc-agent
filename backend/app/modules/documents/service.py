import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents import repository
from app.modules.documents.models import Document, FileRecord
from app.modules.documents.schemas import DocumentUpdate


async def require_owned(db: AsyncSession, document_id: uuid.UUID, owner_id: uuid.UUID):
    document = await repository.owned(db, document_id, owner_id)
    if document is None:
        raise HTTPException(404, "文档不存在或无权访问")
    return document


async def create(db: AsyncSession, owner_id: uuid.UUID, title: str):
    document = Document(
        owner_id=owner_id,
        title=title,
        content={
            "type": "doc",
            "content": [{"type": "paragraph", "attrs": {"id": str(uuid.uuid4())}}],
        },
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)
    return document


async def save(db: AsyncSession, document: Document, data: DocumentUpdate):
    async def check_images(node):
        if node.get("type") == "image":
            file_id = uuid.UUID(node["attrs"]["src"].rsplit("/", 1)[-1])
            file = await db.get(FileRecord, file_id)
            if file is None or file.document_id != document.id:
                raise HTTPException(422, "图片不属于当前文档")
        for child in node.get("content", []):
            await check_images(child)

    await check_images(data.content)
    result = await repository.update_version(db, document, data)
    if result is None:
        await db.rollback()
        raise HTTPException(409, "文档已在其他窗口更新，请保留草稿后重新载入")
    await db.commit()
    return result
