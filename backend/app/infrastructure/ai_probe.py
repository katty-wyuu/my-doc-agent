"""Bounded, redacted provider checks. Never send document content."""

import asyncio
import json
import time

import httpx
from fastapi import HTTPException


class Probe:
    async def request(self, base_url, key, path, payload=None):
        try:
            async with (
                asyncio.timeout(25),
                httpx.AsyncClient(timeout=20, follow_redirects=False) as client,
            ):
                async with client.stream(
                    "POST" if payload is not None else "GET",
                    base_url.rstrip("/") + path,
                    headers={"Authorization": f"Bearer {key}"},
                    **({"json": payload} if payload is not None else {}),
                ) as response:
                    if response.status_code >= 300:
                        detail = {
                            401: "API Key 无效，请检查密钥",
                            403: "账号无权访问该模型或服务",
                            404: "模型或服务不存在，请重新获取模型列表",
                            400: "模型不支持当前请求，请更换模型",
                            402: "服务商账号余额不足",
                            429: "服务商限流或额度不足，请稍后重试",
                        }.get(response.status_code, "模型服务暂时不可用，请稍后重试")
                        raise HTTPException(502, detail)
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 1024 * 1024:
                            raise HTTPException(502, "模型服务响应过大")
                    return json.loads(body)
        except (httpx.TimeoutException, TimeoutError):
            raise HTTPException(504, "连接超时，请稍后重试") from None
        except httpx.HTTPError:
            raise HTTPException(502, "无法连接模型服务，请检查网络后重试") from None
        except (ValueError, UnicodeError):
            raise HTTPException(502, "模型服务返回格式异常") from None

    async def models(self, base_url, key):
        data = await self.request(base_url, key, "/models")
        entries = data.get("data") if isinstance(data, dict) else None
        if not isinstance(entries, list):
            raise HTTPException(502, "模型列表格式异常")
        models = sorted(
            {
                item["id"]
                for item in entries
                if isinstance(item, dict)
                and isinstance(item.get("id"), str)
                and 0 < len(item["id"]) <= 160
                and not any(c.isspace() for c in item["id"])
                and key not in item["id"]
            }
        )
        if not models:
            raise HTTPException(502, "此账号未返回可用模型，请检查权限")
        return models

    async def test(self, base_url, key, model):
        started = time.monotonic()
        data = await self.request(
            base_url,
            key,
            "/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": "Reply only OK."}],
                ("max_completion_tokens" if "api.openai.com" in base_url else "max_tokens"): 64,
            },
        )
        try:
            message = data["choices"][0]["message"]
            content = message.get("content") or message.get("reasoning_content")
            if not isinstance(content, str) or not content.strip():
                raise ValueError
        except (KeyError, IndexError, TypeError, AttributeError, ValueError):
            raise HTTPException(502, "模型未返回有效文本，请更换模型或重试") from None
        return {"ok": True, "latency_ms": round((time.monotonic() - started) * 1000)}
