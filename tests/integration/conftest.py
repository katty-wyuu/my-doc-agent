import os
from pathlib import Path

import httpx
import pytest_asyncio

# Refuse tests against any database that is not explicitly dedicated to tests.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://paperplane:paperplane@127.0.0.1:54329/paperplane_test"
)
assert os.environ["DATABASE_URL"].rsplit("/", 1)[-1] == "paperplane_test"
os.environ["UPLOAD_DIR"] = str(
    Path(__file__).resolve().parents[2] / ".test-uploads" / "integration"
)
os.environ["AI_KEY_FILE"] = str(
    Path(__file__).resolve().parents[2] / ".test-secrets" / "integration.key"
)

from app.core.database import engine  # noqa: E402
from app.main import app, attempts  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def reset_limits():
    attempts.clear()
    yield


@pytest_asyncio.fixture
async def client():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest_asyncio.fixture(scope="session", autouse=True)
async def cleanup_engine():
    yield
    await engine.dispose()
