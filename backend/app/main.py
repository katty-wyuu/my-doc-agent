import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Session
from app.modules.ai.router import router as ai_router
from app.modules.ai.settings import router as ai_settings_router
from app.modules.auth.router import router as auth_router
from app.modules.documents.router import router as documents_router
from app.modules.documents.sharing import router as sharing_router

app = FastAPI(title="纸间 · 智能文档", version="0.1.0")
attempts: dict[str, deque] = defaultdict(deque)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    if request.url.path == "/api/ai/settings" or request.url.path.startswith("/api/ai/settings/"):
        return JSONResponse({"detail": "请检查服务商、模型名称和 API Key 格式"}, status_code=422)
    return await request_validation_exception_handler(request, error)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and origin != settings.app_origin:
            return JSONResponse({"detail": "不允许的请求来源"}, status_code=403)
        # Application payloads are bounded before parsing, including chunked uploads.
        total = 0
        receive = request._receive

        async def bounded_receive():
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > 6 * 1024 * 1024:
                from starlette.exceptions import HTTPException

                raise HTTPException(413, "请求超过大小限制")
            return message

        request._receive = bounded_receive
    if request.url.path in {"/api/auth/login", "/api/auth/register"}:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        queue = attempts[key]
        while queue and queue[0] < now - 60:
            queue.popleft()
        if len(queue) >= 30:
            return JSONResponse({"detail": "尝试次数过多，请稍后再试"}, status_code=429)
        queue.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
async def health():
    async with Session() as db:
        await db.execute(text("SELECT 1"))
    return {"status": "ok"}


for router in (auth_router, documents_router, sharing_router, ai_router, ai_settings_router):
    app.include_router(router, prefix="/api")
