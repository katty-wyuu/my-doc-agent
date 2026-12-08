from fastapi import HTTPException

from app.core.config import settings
from app.infrastructure.secrets import decrypt, encrypt
from app.modules.ai import repository

PROVIDERS = {
    "openai": "https://api.openai.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "moonshot": "https://api.moonshot.cn/v1",
}


async def status(db, user_id):
    config = await repository.find(db, user_id)
    return {
        "provider": config.provider if config else "openai",
        "model": config.model if config else settings.ai_model,
        "has_key": bool(config.encrypted_key) if config else bool(settings.ai_api_key),
        "source": "account" if config else "environment",
    }


async def resolve_key(db, user_id, data):
    if data.api_key:
        return data.api_key
    old = await repository.find(db, user_id)
    if old and old.provider == data.provider:
        return decrypt(old.encrypted_key)
    raise HTTPException(422, "请填写当前服务商的 API Key")


async def save(db, user_id, data):
    key = await resolve_key(db, user_id, data)
    await repository.save(db, user_id, data.provider, data.model, encrypt(key))
    await db.commit()
    db.expire_all()
    return await status(db, user_id)


async def clear(db, user_id):
    await repository.remove(db, user_id)
    await db.commit()
