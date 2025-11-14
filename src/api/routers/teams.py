from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.dependencies import verify_user_or_admin_token
from src.api.schemas import CreateTeamResponse, ErrorResponse, Team, TeamMember
from src.db.services.team_service import TeamService

router = APIRouter(prefix="/team", tags=["Teams"], route_class=DishkaRoute)


@router.post(
    "/add",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateTeamResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Team already exists"},
    },
)
async def create_team(
    team_data: Team,
    team_service: FromDishka[TeamService],
) -> CreateTeamResponse:
    """
    Create team with members (creates/updates users).
    """
    try:
        team = await team_service.create_team(
            team_data.team_name, [member.model_dump() for member in team_data.members]
        )

        team_response = Team(
            team_name=team.team_name,
            members=[
                TeamMember(
                    user_id=member.user_id,
                    username=member.username,
                    is_active=member.is_active,
                )
                for member in team.members
            ],
        )

        return CreateTeamResponse(team=team_response)

    except ValueError as e:
        error_code = str(e)
        if error_code == "TEAM_EXISTS":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "TEAM_EXISTS",
                        "message": "team_name already exists",
                    }
                },
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )


@router.get(
    "/get",
    response_model=Team,
    responses={
        404: {"model": ErrorResponse, "description": "Team not found"},
    },
    dependencies=[Depends(verify_user_or_admin_token)],
)
async def get_team(
    team_name: Annotated[str, Query(description="Уникальное имя команды")],
    team_service: FromDishka[TeamService],
) -> Team:
    """
    Get team with members.
    """
    try:
        team = await team_service.get_team(team_name)

        return Team(
            team_name=team.team_name,
            members=[
                TeamMember(
                    user_id=member.user_id,
                    username=member.username,
                    is_active=member.is_active,
                )
                for member in team.members
            ],
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "NOT_FOUND", "message": "Team not found"}},
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )
