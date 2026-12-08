import io
import uuid

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.modules.documents.models import FileRecord

MAX_FILE_SIZE = 5 * 1024 * 1024


def sanitize_image(raw: bytes) -> tuple[bytes, str]:
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if (
                image.format not in {"PNG", "JPEG", "WEBP"}
                or image.width * image.height > 20_000_000
            ):
                raise ValueError
            image.load()
            output = io.BytesIO()
            # Re-encode to discard metadata and trailing payloads.
            image.convert("RGBA").save(output, format="PNG")
            return output.getvalue(), "image/png"
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(
            422, "请上传有效的 PNG、JPEG 或 WebP 图片（不超过 2000 万像素）"
        ) from None


async def upload(db: AsyncSession, document_id: uuid.UUID, file: UploadFile):
    raw = await file.read(MAX_FILE_SIZE + 1)
    if len(raw) > MAX_FILE_SIZE:
        raise HTTPException(413, "图片不能超过 5 MB")
    safe, media_type = await run_in_threadpool(sanitize_image, raw)
    record = FileRecord(id=uuid.uuid4(), document_id=document_id, media_type=media_type)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / str(record.id)
    await run_in_threadpool(path.write_bytes, safe)
    try:
        db.add(record)
        await db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"id": str(record.id), "url": f"/api/files/{record.id}"}
