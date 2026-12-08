from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import current_user
from app.infrastructure.ai_probe import Probe
from app.modules.ai import service
from app.modules.ai.schemas import ConfigInput, ProviderInput
from app.modules.auth.models import User

router = APIRouter(prefix="/ai/settings", tags=["ai"])


@router.get("")
async def read_config(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await service.status(db, user.id)


@router.put("")
async def save_config(
    data: ConfigInput,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.save(db, user.id, data)


@router.delete("", status_code=204)
async def clear_config(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await service.clear(db, user.id)


def get_probe():
    return Probe()


@router.post("/models")
async def list_models(
    data: ProviderInput,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    probe: Probe = Depends(get_probe),
):
    key = await service.resolve_key(db, user.id, data)
    return {"models": await probe.models(service.PROVIDERS[data.provider], key)}


@router.post("/test")
async def test_connection(
    data: ConfigInput,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    probe: Probe = Depends(get_probe),
):
    key = await service.resolve_key(db, user.id, data)
    return await probe.test(service.PROVIDERS[data.provider], key, data.model)
