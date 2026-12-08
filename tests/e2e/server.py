"""Isolated e2e application: real database/business routes, controlled model adapter only."""

import os

os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://paperplane:paperplane@127.0.0.1:54329/paperplane_test"
)
os.environ["APP_ORIGIN"] = "http://127.0.0.1:5174"
os.environ["AI_KEY_FILE"] = ".test-secrets/e2e.key"
os.environ["UPLOAD_DIR"] = ".test-uploads/e2e"

from app.infrastructure.ai import ModelAdapter, get_model  # noqa: E402
from app.infrastructure.ai_probe import Probe  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.ai.settings import get_probe  # noqa: E402


class FixtureModel(ModelAdapter):
    async def generate(self, action: str, text: str) -> str:
        return "这是一份清晰的文档摘要。\n让想法自然发生。"


app.dependency_overrides[get_model] = FixtureModel


class FixtureProbe(Probe):
    async def models(self, base_url, key):
        return ["deepseek-chat", "deepseek-reasoner"]

    async def test(self, base_url, key, model):
        from fastapi import HTTPException

        if key == "invalid-test-key":
            raise HTTPException(502, "API Key 无效，请检查密钥")
        return {"ok": True, "latency_ms": 12}


app.dependency_overrides[get_probe] = FixtureProbe
