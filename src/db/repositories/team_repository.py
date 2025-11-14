from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from src.db.models import Team, User


class TeamRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, team_name: str) -> Team:
        """
        Create a new team in the database.

        Args:
            team_name (str): Name of the team.

        Returns:
            Team: The created Team object.
        """
        new_team = Team(team_name=team_name)
        self.session.add(new_team)
        await self.session.commit()
        await self.session.refresh(new_team)
        return new_team

    async def get_by_name(self, team_name: str) -> Team | None:
        """
        Retrieve a team by its name.

        Args:
            team_name (str): Name of the team.

        Returns:
            Team | None: The Team object if found, otherwise None.
        """
        result = await self.session.execute(
            select(Team)
            .options(selectinload(Team.members))
            .where(Team.team_name == team_name)
        )
        return result.scalars().first()

    async def add_user_to_team(self, team_name: str, user: User) -> Team | None:
        """
        Add a user to a team.

        Args:
            team_name (str): Name of the team.
            user (User): User object to be added to the team.

        Returns:
            Team | None: The updated Team object if found, otherwise None.
        """
        team = await self.get_by_name(team_name)
        if team:
            team.members.append(user)
            self.session.add(team)
            await self.session.commit()
            await self.session.refresh(team)
            return team
        return None

    async def remove_users_from_team(self, team_name: str) -> Team | None:
        """
        Remove users from a team.

        Args:
            team_name (str): Name of the team.

        Returns:
            Team | None: The updated Team object if found, otherwise None.
        """
        team = await self.get_by_name(team_name)
        if team:
            team.members.clear()
            await self.session.commit()
            await self.session.refresh(team)
            return team
        return None
