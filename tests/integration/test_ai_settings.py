import json
import uuid

import httpx
import pytest
from app.core.database import Session
from app.infrastructure.ai import get_model
from app.infrastructure.secrets import decrypt
from app.main import app
from app.modules.ai.models import AIConfig
from app.modules.auth.models import User
from test_api import register

DATA = {"provider": "deepseek", "model": "deepseek-chat", "api_key": "fixture-only-key"}


async def test_settings_auth_persistence_isolation_and_cleanup(client):
    for method, path in [
        ("GET", ""),
        ("PUT", ""),
        ("DELETE", ""),
        ("POST", "/models"),
        ("POST", "/test"),
    ]:
        response = await client.request(method, "/api/ai/settings" + path, json=DATA)
        assert response.status_code == 401
    credentials = await register(client)
    user_id = uuid.UUID((await client.get("/api/auth/me")).json()["id"])
    response = await client.put("/api/ai/settings", json=DATA)
    assert response.status_code == 200
    assert response.json()["source"] == "account"
    assert response.json()["has_key"]
    assert DATA["api_key"] not in response.text
    async with Session() as db:
        stored = await db.get(AIConfig, user_id)
        assert DATA["api_key"] not in stored.encrypted_key
        assert decrypt(stored.encrypted_key) == DATA["api_key"]
        adapter = await get_model(await db.get(User, user_id), db)
        assert adapter.api_key == DATA["api_key"]
        assert adapter.model == DATA["model"]
        assert adapter.base_url == "https://api.deepseek.com/v1"
    await client.post("/api/auth/logout")
    await client.post("/api/auth/login", json=credentials)
    assert (await client.get("/api/ai/settings")).json()["source"] == "account"
    updated = await client.put("/api/ai/settings", json={**DATA, "api_key": "", "model": "another"})
    assert updated.json()["model"] == "another"
    assert (
        await client.put("/api/ai/settings", json={**DATA, "provider": "moonshot", "api_key": ""})
    ).status_code == 422
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as other:
        await register(other)
        assert (await other.get("/api/ai/settings")).json()["source"] == "environment"
        assert (
            await other.post("/api/ai/settings/test", json={**DATA, "api_key": ""})
        ).status_code == 422
    assert (await client.delete("/api/ai/settings")).status_code == 204
    assert (await client.get("/api/ai/settings")).json()["source"] == "environment"


@pytest.mark.parametrize("path,method", [("", "PUT"), ("/models", "POST"), ("/test", "POST")])
async def test_validation_does_not_reflect_secrets(client, path, method):
    await register(client)
    for data in [
        {**DATA, "provider": "invalid", "api_key": "private-secret"},
        {**DATA, "api_key": "secret with spaces"},
    ]:
        response = await client.request(method, "/api/ai/settings" + path, json=data)
        assert response.status_code == 422
        assert data["api_key"] not in response.text


def mock_network(monkeypatch, respond):
    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(respond), **kwargs),
    )


async def test_models_test_and_generation_use_saved_key_without_real_network(client, monkeypatch):
    await register(client)
    seen = []

    def respond(outgoing):
        assert outgoing.headers["authorization"] == "Bearer fixture-only-key"
        seen.append(outgoing.url.path)
        if outgoing.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"id": "deepseek-chat"},
                        {"id": "deepseek-chat"},
                        {"id": "another"},
                        {"id": ""},
                        {"id": 1},
                        {"id": "bad id"},
                        {"id": DATA["api_key"]},
                    ]
                },
            )
        payload = json.loads(outgoing.content)
        assert payload["model"] == "deepseek-chat"
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}]})

    mock_network(monkeypatch, respond)
    response = await client.post("/api/ai/settings/models", json=DATA)
    assert response.json()["models"] == ["another", "deepseek-chat"]
    response = await client.post("/api/ai/settings/test", json=DATA)
    assert response.json()["ok"]
    assert response.json()["latency_ms"] >= 0
    assert (await client.get("/api/ai/settings")).json()["source"] == "environment"
    await client.put("/api/ai/settings", json=DATA)
    assert (await client.post("/api/ai/settings/test", json={**DATA, "api_key": ""})).json()["ok"]
    user_id = uuid.UUID((await client.get("/api/auth/me")).json()["id"])
    async with Session() as db:
        adapter = await get_model(await db.get(User, user_id), db)
        assert await adapter.generate("summary", "待处理文档") == "OK"
    assert seen == [
        "/v1/models",
        "/v1/chat/completions",
        "/v1/chat/completions",
        "/v1/chat/completions",
    ]


@pytest.mark.parametrize(
    "upstream,expected",
    [(401, "API Key 无效"), (403, "无权"), (404, "不存在"), (429, "限流"), (500, "暂时不可用")],
)
async def test_probe_errors_redacted_and_retry(client, monkeypatch, upstream, expected):
    await register(client)
    calls = 0

    def respond(outgoing):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(upstream, text="private-upstream " + DATA["api_key"])
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}]})

    mock_network(monkeypatch, respond)
    response = await client.post("/api/ai/settings/test", json=DATA)
    assert response.status_code == 502
    assert expected in response.json()["detail"]
    assert DATA["api_key"] not in response.text
    assert "private-upstream" not in response.text
    assert (await client.post("/api/ai/settings/test", json=DATA)).json()["ok"]


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("timeout", 504),
        ("network", 502),
        ("json", 502),
        ("empty", 502),
        ("oversize", 502),
        ("redirect", 502),
    ],
)
async def test_probe_malformed_timeout_and_network(client, monkeypatch, kind, expected):
    await register(client)

    def respond(outgoing):
        if kind == "timeout":
            raise httpx.ReadTimeout("private " + DATA["api_key"])
        if kind == "network":
            raise httpx.ConnectError("private " + DATA["api_key"])
        if kind == "json":
            return httpx.Response(200, text="private " + DATA["api_key"])
        if kind == "oversize":
            return httpx.Response(200, content=b"x" * (1024 * 1024 + 1))
        if kind == "redirect":
            return httpx.Response(302, headers={"location": "http://private.example"})
        return httpx.Response(200, json={"choices": []})

    mock_network(monkeypatch, respond)
    response = await client.post("/api/ai/settings/test", json=DATA)
    assert response.status_code == expected
    assert DATA["api_key"] not in response.text


async def test_corrupt_ciphertext_is_recoverable(client):
    await register(client)
    await client.put("/api/ai/settings", json=DATA)
    user_id = uuid.UUID((await client.get("/api/auth/me")).json()["id"])
    async with Session() as db:
        stored = await db.get(AIConfig, user_id)
        stored.encrypted_key = "invalid-ciphertext"
        await db.commit()
    response = await client.post("/api/ai/settings/test", json={**DATA, "api_key": ""})
    assert response.status_code == 503
    assert "invalid-ciphertext" not in response.text
    assert (await client.put("/api/ai/settings", json=DATA)).status_code == 200


async def test_missing_master_key_never_recreated_for_read(client, monkeypatch, tmp_path):
    from app.core.config import settings

    await register(client)
    await client.put("/api/ai/settings", json=DATA)
    missing = tmp_path / "missing.key"
    monkeypatch.setattr(settings, "ai_key_file", missing)
    response = await client.post("/api/ai/settings/test", json={**DATA, "api_key": ""})
    assert response.status_code == 503
    assert not missing.exists()
