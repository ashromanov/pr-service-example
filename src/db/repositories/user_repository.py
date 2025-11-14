from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.db.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self, user_id: str, username: str, team_name: str, is_active: bool
    ) -> User:
        """
        Create a new user in the database.

        Args:
            user_id (str): Unique identifier for the user.
            username (str): Username of the user.
            team_name (str): Name of the team the user belongs to.
            is_active (bool): Indicates if the user is active.

        Returns:
            User: The created User object.
        """
        new_user = User(
            user_id=user_id,
            username=username,
            team_name=team_name,
            is_active=is_active,
        )
        self.session.add(new_user)
        await self.session.commit()
        await self.session.refresh(new_user)
        return new_user

    async def get_by_id(self, user_id: str) -> User | None:
        """
        Retrieve a user by their unique identifier.

        Args:
            user_id (str): Unique identifier for the user.

        Returns:
            User | None: The User object if found, otherwise None.
        """
        result = await self.session.execute(select(User).where(User.user_id == user_id))
        return result.scalars().first()

    async def update_user(
        self, user_id: str, attributes: dict[str, Any]
    ) -> User | None:
        """
        Update an existing user in the database.

        Args:
            user_id (str): ID of the user to update.
            attributes (dict[str, Any]): Dictionary of attribute names and new values.

        Returns:
            User | None: Updated user object, or None if user not found.
        """
        user = await self.get_by_id(user_id)
        if not user:
            return None

        for key, value in attributes.items():
            if hasattr(user, key):
                setattr(user, key, value)

        await self.session.commit()
        await self.session.refresh(user)
        return user
