import asyncio
import json
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import current_user
from app.infrastructure.ai import ModelAdapter, get_model
from app.modules.auth.models import User
from app.modules.documents.service import require_owned

router = APIRouter(tags=["ai"])


class AIRequest(BaseModel):
    action: Literal["polish", "summary", "translate"]
    version: int = Field(ge=1)


@router.post("/documents/{document_id}/ai")
async def generate(
    document_id: uuid.UUID,
    data: AIRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
    model: ModelAdapter = Depends(get_model),
):
    document = await require_owned(db, document_id, user.id)
    if document.version != data.version:
        raise HTTPException(409, "文档版本已变化，请重新载入")
    if not document.plain_text.strip():
        raise HTTPException(422, "请先写一些正文")
    if len(document.plain_text) > 20000:
        raise HTTPException(422, "AI 单次最多处理 20000 字")
    if type(model) is ModelAdapter and (not model.api_key or not model.model):
        raise HTTPException(503, "尚未配置 AI，请打开 AI 设置填写 API Key 和模型。")
    text = document.plain_text

    async def events():
        task = asyncio.create_task(model.generate(data.action, text))
        try:
            yield ": connected\n\n"
            while not task.done():
                done, _ = await asyncio.wait({task}, timeout=10)
                if not done:
                    yield ": heartbeat\n\n"
            result = await task
            # Plain text is deliberately inserted as text nodes, never interpreted as HTML.
            content = {
                "type": "doc",
                "content": [
                    {
                        "type": "paragraph",
                        "attrs": {"id": str(uuid.uuid4())},
                        "content": [{"type": "text", "text": line}],
                    }
                    if line
                    else {"type": "paragraph", "attrs": {"id": str(uuid.uuid4())}}
                    for line in result.splitlines()
                ],
            }
            payload = {
                "operation": "replace_document",
                "version": data.version,
                "document_id": str(document_id),
                "content": content,
                "text": result,
            }
            yield f"event: preview\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
        except asyncio.CancelledError:
            raise
        except Exception:
            yield 'event: error\ndata: {"detail":"AI 生成失败，请检查模型配置后重试"}\n\n'
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
