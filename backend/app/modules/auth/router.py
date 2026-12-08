from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import current_user, digest_token
from app.modules.auth import service
from app.modules.auth.models import SessionToken, User
from app.modules.auth.schemas import Credentials, Register, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
async def register(data: Register, response: Response, db: AsyncSession = Depends(get_db)):
    return await service.register(db, data, response)


@router.post("/login", response_model=UserOut)
async def login(data: Credentials, response: Response, db: AsyncSession = Depends(get_db)):
    return await service.login(db, data, response)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(current_user)):
    return user


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    await db.execute(
        delete(SessionToken).where(
            SessionToken.digest == digest_token(request.cookies.get("session", ""))
        )
    )
    await db.commit()
    response.delete_cookie("session", path="/")
