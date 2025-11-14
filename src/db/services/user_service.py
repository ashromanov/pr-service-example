from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import User
from src.db.repositories.user_repository import UserRepository


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def get_user_by_id(self, user_id: str) -> User | None:
        """Retrieve a user by their unique identifier."""
        return await self.user_repo.get_by_id(user_id)

    async def set_user_active_status(self, user_id: str, is_active: bool) -> User:
        """Set user active status."""
        user = await self.user_repo.update_user(user_id, {"is_active": is_active})
        if not user:
            raise ValueError("NOT_FOUND")
        return user
