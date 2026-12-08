from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert

from app.modules.ai.models import AIConfig


async def find(db, user_id):
    return await db.get(AIConfig, user_id)


async def save(db, user_id, provider, model, encrypted_key):
    values = dict(user_id=user_id, provider=provider, model=model, encrypted_key=encrypted_key)
    await db.execute(
        insert(AIConfig)
        .values(**values)
        .on_conflict_do_update(index_elements=[AIConfig.user_id], set_=values)
    )


async def remove(db, user_id):
    await db.execute(delete(AIConfig).where(AIConfig.user_id == user_id))
