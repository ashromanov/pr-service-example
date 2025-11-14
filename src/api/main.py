"""Main FastAPI application."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from src.api.routers import pull_requests, teams, users
from src.di.providers import DatabaseProvider, ServiceProvider


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    yield


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        lifespan=lifespan,
    )

    container = make_async_container(DatabaseProvider(), ServiceProvider())
    setup_dishka(container, app)

    app.include_router(teams.router)
    app.include_router(users.router)
    app.include_router(pull_requests.router)

    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "healthy"}

    return app


app = create_app()
