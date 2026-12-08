import asyncio
import io
import uuid

import httpx
import pytest
from app.core.config import settings
from app.infrastructure.ai import ModelAdapter, get_model
from app.main import app
from PIL import Image


async def register(client, email=None):
    data = {
        "name": "测试用户",
        "email": email or f"u{uuid.uuid4().hex}@example.com",
        "password": "correct-password",
    }
    response = await client.post("/api/auth/register", json=data)
    assert response.status_code == 201, response.text
    return data


async def create(client):
    response = await client.post("/api/documents", json={"title": "测试文档"})
    assert response.status_code == 201, response.text
    return response.json()


def draft(doc, text="可靠保存的正文"):
    return {
        "title": "更新后的文档",
        "version": doc["version"],
        "content": {
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "attrs": {"id": "stable-block"},
                    "content": [{"type": "text", "text": text}],
                }
            ],
        },
    }


def png():
    out = io.BytesIO()
    Image.new("RGB", (4, 4), "purple").save(out, format="PNG")
    return out.getvalue()


async def test_authentication_validation_and_logout(client):
    assert (await client.get("/api/documents")).status_code == 401
    data = await register(client)
    assert (await client.get("/api/auth/me")).json()["name"] == data["name"]
    assert (await client.post("/api/auth/register", json=data)).status_code == 409
    assert (
        await client.post("/api/auth/register", json={**data, "email": "bad", "password": "short"})
    ).status_code == 422
    assert (
        await client.post(
            "/api/auth/register", json=data, headers={"Origin": "https://evil.example"}
        )
    ).status_code == 403
    assert (await client.post("/api/auth/logout")).status_code == 204
    assert (await client.get("/api/auth/me")).status_code == 401
    assert (
        await client.post("/api/auth/login", json={**data, "password": "wrong-password"})
    ).status_code == 401
    assert (await client.post("/api/auth/login", json=data)).status_code == 200


async def test_crud_persistence_and_stale_version(client):
    await register(client)
    doc = await create(client)
    url = f"/api/documents/{doc['id']}"
    response = await client.patch(url, json=draft(doc))
    assert response.status_code == 200, response.text
    assert response.json()["version"] == 2
    persisted = (await client.get(url)).json()
    assert persisted["plain_text"] == "可靠保存的正文"
    assert persisted["content"]["content"][0]["attrs"]["id"] == "stable-block"
    assert (await client.patch(url, json=draft(doc, "stale"))).status_code == 409
    assert (await client.get(url)).json()["plain_text"] == "可靠保存的正文"
    assert (await client.delete(url)).status_code == 204
    assert (await client.get(url)).status_code == 404


async def test_concurrent_updates_are_atomic(client):
    await register(client)
    doc = await create(client)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", cookies=client.cookies
    ) as other:
        results = await asyncio.gather(
            client.patch(f"/api/documents/{doc['id']}", json=draft(doc, "one")),
            other.patch(f"/api/documents/{doc['id']}", json=draft(doc, "two")),
        )
    assert sorted(r.status_code for r in results) == [200, 409]


async def test_cross_user_access_denied(client):
    await register(client)
    doc = await create(client)
    await client.post("/api/auth/logout")
    await register(client)
    url = f"/api/documents/{doc['id']}"
    assert (await client.get("/api/documents")).json() == []
    for response in [
        await client.get(url),
        await client.patch(url, json=draft(doc)),
        await client.delete(url),
        await client.post(url + "/share"),
        await client.post(url + "/ai", json={"action": "summary", "version": 1}),
        await client.post(url + "/files", files={"file": ("test.png", png(), "image/png")}),
    ]:
        assert response.status_code == 404, response.text


async def test_files_and_share_revocation(client):
    await register(client)
    doc = await create(client)
    url = f"/api/documents/{doc['id']}"
    response = await client.post(url + "/files", files={"file": ("test.png", png(), "image/png")})
    assert response.status_code == 201, response.text
    file_url = response.json()["url"]
    assert (await client.get(file_url)).status_code == 200
    assert (
        await client.post(url + "/files", files={"file": ("bad.png", b"not an image", "image/png")})
    ).status_code == 422
    assert (
        await client.post(
            url + "/files", files={"file": ("big.png", b"x" * (5 * 1024 * 1024 + 1), "image/png")}
        )
    ).status_code == 413
    token = (await client.post(url + "/share")).json()["token"]
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as guest:
        assert (await guest.get(file_url)).status_code == 401
        assert (await guest.get(f"/api/shares/{token}")).status_code == 200
        assert (await guest.get(file_url, params={"share": token})).status_code == 200
        assert (await guest.patch(url, json=draft(doc))).status_code == 401
        await client.delete(url + "/share")
        assert (await guest.get(f"/api/shares/{token}")).status_code == 404
        assert (await guest.get(file_url, params={"share": token})).status_code == 404


async def test_json_validation_and_image_ownership(client):
    await register(client)
    doc = await create(client)
    data = draft(doc)
    data["content"]["content"][0]["attrs"] = {}
    assert (await client.patch(f"/api/documents/{doc['id']}", json=data)).status_code == 422
    data = draft(doc)
    data["content"]["content"][0]["content"][0]["marks"] = [
        {"type": "link", "attrs": {"href": "javascript:alert(1)"}}
    ]
    assert (await client.patch(f"/api/documents/{doc['id']}", json=data)).status_code == 422


class FixtureModel(ModelAdapter):
    async def generate(self, action, text):
        return "测试生成的摘要\n第二段内容"


class FailedModel(ModelAdapter):
    async def generate(self, action, text):
        raise RuntimeError("private provider credentials must never leak")


async def test_ai_preview_version_configuration_and_errors(client, monkeypatch):
    await register(client)
    doc = await create(client)
    url = f"/api/documents/{doc['id']}"
    await client.patch(url, json=draft(doc))
    monkeypatch.setattr(settings, "ai_api_key", "")
    assert (
        await client.post(url + "/ai", json={"action": "summary", "version": 2})
    ).status_code == 503
    assert (
        await client.post(url + "/ai", json={"action": "summary", "version": 1})
    ).status_code == 409
    try:
        app.dependency_overrides[get_model] = FixtureModel
        response = await client.post(url + "/ai", json={"action": "summary", "version": 2})
        assert response.status_code == 200
        assert "event: preview" in response.text
        assert "测试生成的摘要" in response.text
        assert (await client.get(url)).json()["plain_text"] == "可靠保存的正文"
        app.dependency_overrides[get_model] = FailedModel
        response = await client.post(url + "/ai", json={"action": "summary", "version": 2})
        assert "event: error" in response.text
        assert "credentials" not in response.text
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("text", ["", "a" * 20001])
async def test_ai_input_boundaries(client, text):
    await register(client)
    doc = await create(client)
    url = f"/api/documents/{doc['id']}"
    await client.patch(url, json=draft(doc, text))
    assert (
        await client.post(url + "/ai", json={"action": "summary", "version": 2})
    ).status_code == 422
