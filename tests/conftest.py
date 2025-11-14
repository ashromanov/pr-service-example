"""Pytest configuration and fixtures."""

from typing import AsyncGenerator

import pytest
import pytest_asyncio
from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from src.api.routers import pull_requests, teams, users
from src.di.providers import DatabaseProvider, ServiceProvider
from src.settings import settings


@pytest_asyncio.fixture(scope="function")
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    """Create test database engine."""
    db_url = settings.database.get_async_url()

    engine = create_async_engine(db_url, echo=False)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_db(test_engine: AsyncEngine):
    """Clean database before each test."""
    async with test_engine.connect() as conn:
        await conn.execute(text("DELETE FROM pull_requests"))
        await conn.execute(text("DELETE FROM users"))
        await conn.execute(text("DELETE FROM teams"))
        await conn.commit()


@pytest_asyncio.fixture
async def app() -> FastAPI:
    """Create FastAPI test application."""
    test_app = FastAPI()

    container = make_async_container(DatabaseProvider(), ServiceProvider())
    setup_dishka(container, test_app)

    test_app.include_router(teams.router)
    test_app.include_router(users.router)
    test_app.include_router(pull_requests.router)

    @test_app.get("/health")
    async def health_check() -> dict[str, str]:
        return {"status": "healthy"}

    return test_app


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """Create async HTTP client for testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest.fixture
def admin_headers() -> dict[str, str]:
    """Get admin authentication headers."""
    return {"Authorization": f"Bearer {settings.security.admin_token}"}


@pytest.fixture
def user_headers() -> dict[str, str]:
    """Get user authentication headers."""
    return {"Authorization": f"Bearer {settings.security.user_token}"}
