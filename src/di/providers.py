"""
Providers for the application. Check out what is Ioc/DI in Python.
"""

from typing import AsyncIterable

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from src.db.services.pr_service import PullRequestService
from src.db.services.team_service import TeamService
from src.db.services.user_service import UserService
from src.settings import settings


class DatabaseProvider(Provider):
    """Database provider for dependency injection."""

    @provide(scope=Scope.APP)
    def get_engine(self) -> AsyncEngine:
        """Create and provide database engine."""
        engine = create_async_engine(
            settings.database.get_async_url(),
        )
        return engine

    @provide(scope=Scope.REQUEST)
    async def get_session(self, engine: AsyncEngine) -> AsyncIterable[AsyncSession]:
        """Create and provide database session."""
        async with AsyncSession(engine) as session:
            yield session


class ServiceProvider(Provider):
    """Provider for DB services."""

    @provide(scope=Scope.REQUEST)
    def get_user_service(self, session: AsyncSession) -> UserService:
        """Provide UserService instance."""
        return UserService(session)

    @provide(scope=Scope.REQUEST)
    def get_team_service(self, session: AsyncSession) -> TeamService:
        """Provide TeamService instance."""
        return TeamService(session)

    @provide(scope=Scope.REQUEST)
    def get_pr_service(self, session: AsyncSession) -> PullRequestService:
        """Provide PullRequestService instance."""
        return PullRequestService(session)
