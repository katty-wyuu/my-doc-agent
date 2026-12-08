import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import digest_token, hash_password, verify_password
from app.modules.auth import repository
from app.modules.auth.models import SessionToken, User
from app.modules.auth.schemas import Credentials, Register


async def issue_session(db: AsyncSession, user: User, response: Response):
    token = secrets.token_urlsafe(32)
    db.add(
        SessionToken(
            digest=digest_token(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )
    )
    await db.commit()
    response.set_cookie(
        "session",
        token,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        max_age=604800,
        path="/",
    )
    return user


async def register(db: AsyncSession, data: Register, response: Response):
    user = User(
        email=str(data.email).casefold(),
        name=data.name.strip(),
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "此邮箱已注册") from None
    return await issue_session(db, user, response)


async def login(db: AsyncSession, data: Credentials, response: Response):
    user = await repository.by_email(db, str(data.email))
    # Also perform a hash for unknown accounts to reduce account-enumeration timing differences.
    stored = user.password_hash if user else hash_password("unknown-account")
    valid = verify_password(data.password, stored)
    if user is None or not valid:
        raise HTTPException(401, "邮箱或密码不正确")
    return await issue_session(db, user, response)
