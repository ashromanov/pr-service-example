"""Database initialization script."""

import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from src.db.models import Base
from src.settings import settings


async def init_db() -> None:
    """Initialize database tables."""
    engine = create_async_engine(settings.database.get_async_url())

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("Database tables created successfully!")


if __name__ == "__main__":
    asyncio.run(init_db())
