from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Team
from src.db.repositories.team_repository import TeamRepository
from src.db.repositories.user_repository import UserRepository


class TeamService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.team_repo = TeamRepository(session)
        self.user_repo = UserRepository(session)

    async def create_team(
        self, team_name: str, members_data: list[dict[str, str | bool]]
    ) -> Team:
        """Create team with members (creates/updates users)."""
        existing_team = await self.team_repo.get_by_name(team_name)
        if existing_team:
            raise ValueError("TEAM_EXISTS")

        team = await self.team_repo.add(team_name)

        for member_data in members_data:
            user_id = str(member_data["user_id"])
            username = str(member_data["username"])
            is_active = bool(member_data["is_active"])

            existing_user = await self.user_repo.get_by_id(user_id)
            if existing_user:
                await self.user_repo.update_user(
                    user_id,
                    {
                        "username": username,
                        "team_name": team_name,
                        "is_active": is_active,
                    },
                )
            else:
                await self.user_repo.add(user_id, username, team_name, is_active)

        await self.session.refresh(team, attribute_names=["members"])
        return team

    async def get_team(self, team_name: str) -> Team:
        """Get team with members."""
        team = await self.team_repo.get_by_name(team_name)
        if not team:
            raise ValueError("NOT_FOUND")
        return team
