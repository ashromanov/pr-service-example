"""User management API routes."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.dependencies import verify_admin_token, verify_user_or_admin_token
from src.api.schemas import (
    ErrorResponse,
    GetUserReviewsResponse,
    PullRequestShort,
    PullRequestStatus,
    SetUserIsActiveRequest,
    SetUserIsActiveResponse,
    User,
)
from src.db.services.pr_service import PullRequestService
from src.db.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"], route_class=DishkaRoute)


@router.post(
    "/setIsActive",
    response_model=SetUserIsActiveResponse,
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        401: {"model": ErrorResponse, "description": "Invalid/missing admin token"},
    },
    dependencies=[Depends(verify_admin_token)],
)
async def set_user_active_status(
    request: SetUserIsActiveRequest,
    user_service: FromDishka[UserService],
) -> SetUserIsActiveResponse:
    """Set user active status."""
    try:
        user = await user_service.set_user_active_status(
            request.user_id, request.is_active
        )

        return SetUserIsActiveResponse(
            user=User(
                user_id=user.user_id,
                username=user.username,
                team_name=user.team_name,
                is_active=user.is_active,
            )
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "NOT_FOUND", "message": "User not found"}},
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )


@router.get(
    "/getReview",
    response_model=GetUserReviewsResponse,
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
    },
    dependencies=[Depends(verify_user_or_admin_token)],
)
async def get_user_reviews(
    user_id: Annotated[str, Query(description="Идентификатор пользователя")],
    pr_service: FromDishka[PullRequestService],
) -> GetUserReviewsResponse:
    """Get PRs where user is assigned as reviewer."""
    try:
        prs = await pr_service.get_user_reviews(user_id)

        return GetUserReviewsResponse(
            user_id=user_id,
            pull_requests=[
                PullRequestShort(
                    pull_request_id=pr.pull_request_id,
                    pull_request_name=pr.pull_request_name,
                    author_id=pr.author_id,
                    status=PullRequestStatus(pr.status.value),
                )
                for pr in prs
            ],
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "NOT_FOUND", "message": "User not found"}},
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )
