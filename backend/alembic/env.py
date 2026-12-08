import asyncio

from alembic import context
from app.core.config import settings
from app.core.database import Base
from app.modules.ai import models as ai_models  # noqa: F401
from app.modules.auth import models as auth_models  # noqa: F401
from app.modules.documents import models as document_models  # noqa: F401
from sqlalchemy.ext.asyncio import create_async_engine


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run():
    engine = create_async_engine(settings.database_url)
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()


asyncio.run(run())
