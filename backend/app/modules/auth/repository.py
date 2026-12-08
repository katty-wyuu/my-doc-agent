from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import SessionToken, User


async def by_email(db: AsyncSession, email: str):
    return await db.scalar(select(User).where(User.email == email.casefold()))


async def session_by_digest(db: AsyncSession, digest: str):
    return await db.get(SessionToken, digest)
