from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import verify_admin_token
from src.api.schemas import (
    CreatePullRequestRequest,
    CreatePullRequestResponse,
    ErrorResponse,
    MergePullRequestRequest,
    MergePullRequestResponse,
    PullRequest,
    PullRequestStatus,
    ReassignPullRequestRequest,
    ReassignPullRequestResponse,
)
from src.db.services.pr_service import PullRequestService

router = APIRouter(
    prefix="/pullRequest", tags=["PullRequests"], route_class=DishkaRoute
)


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=CreatePullRequestResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Author/team not found"},
        409: {"model": ErrorResponse, "description": "PR already exists"},
    },
    dependencies=[Depends(verify_admin_token)],
)
async def create_pull_request(
    request: CreatePullRequestRequest,
    pr_service: FromDishka[PullRequestService],
) -> CreatePullRequestResponse:
    """
    Create PR and automatically assign up to 2 reviewers from author's team.
    """
    try:
        pr = await pr_service.create_pr(
            request.pull_request_id,
            request.pull_request_name,
            request.author_id,
        )

        assigned_reviewers = (
            pr.assigned_reviewers.split(";") if pr.assigned_reviewers else []
        )

        return CreatePullRequestResponse(
            pr=PullRequest(
                pull_request_id=pr.pull_request_id,
                pull_request_name=pr.pull_request_name,
                author_id=pr.author_id,
                status=PullRequestStatus(pr.status.value),
                assigned_reviewers=assigned_reviewers,
                createdAt=pr.createdAt,
                mergedAt=pr.mergedAt,
            )
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "PR_EXISTS":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {"code": "PR_EXISTS", "message": "PR id already exists"}
                },
            )
        elif "NOT_FOUND" in error_code:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "NOT_FOUND",
                        "message": "Author or team not found",
                    }
                },
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )


@router.post(
    "/merge",
    response_model=MergePullRequestResponse,
    responses={
        404: {"model": ErrorResponse, "description": "PR not found"},
    },
    dependencies=[Depends(verify_admin_token)],
)
async def merge_pull_request(
    request: MergePullRequestRequest,
    pr_service: FromDishka[PullRequestService],
) -> MergePullRequestResponse:
    """
    Mark PR as MERGED (idempotent operation).
    """
    try:
        pr = await pr_service.merge_pr(request.pull_request_id)

        assigned_reviewers = (
            pr.assigned_reviewers.split(";") if pr.assigned_reviewers else []
        )

        return MergePullRequestResponse(
            pr=PullRequest(
                pull_request_id=pr.pull_request_id,
                pull_request_name=pr.pull_request_name,
                author_id=pr.author_id,
                status=PullRequestStatus(pr.status.value),
                assigned_reviewers=assigned_reviewers,
                createdAt=pr.createdAt,
                mergedAt=pr.mergedAt,
            )
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "NOT_FOUND", "message": "PR not found"}},
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )


@router.post(
    "/reassign",
    response_model=ReassignPullRequestResponse,
    responses={
        404: {"model": ErrorResponse, "description": "PR or user not found"},
        409: {"model": ErrorResponse, "description": "Domain rule violations"},
    },
    dependencies=[Depends(verify_admin_token)],
)
async def reassign_reviewer(
    request: ReassignPullRequestRequest,
    pr_service: FromDishka[PullRequestService],
) -> ReassignPullRequestResponse:
    """
    Reassign specific reviewer to another from their team.
    """
    try:
        pr, new_reviewer_id = await pr_service.reassign_reviewer(
            request.pull_request_id,
            request.old_user_id,
        )

        assigned_reviewers = (
            pr.assigned_reviewers.split(";") if pr.assigned_reviewers else []
        )

        return ReassignPullRequestResponse(
            pr=PullRequest(
                pull_request_id=pr.pull_request_id,
                pull_request_name=pr.pull_request_name,
                author_id=pr.author_id,
                status=PullRequestStatus(pr.status.value),
                assigned_reviewers=assigned_reviewers,
                createdAt=pr.createdAt,
                mergedAt=pr.mergedAt,
            ),
            replaced_by=new_reviewer_id,
        )

    except ValueError as e:
        error_code = str(e)
        if error_code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {"code": "NOT_FOUND", "message": "PR or user not found"}
                },
            )
        elif error_code == "PR_MERGED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "PR_MERGED",
                        "message": "cannot reassign on merged PR",
                    }
                },
            )
        elif error_code == "NOT_ASSIGNED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "NOT_ASSIGNED",
                        "message": "reviewer is not assigned to this PR",
                    }
                },
            )
        elif error_code == "NO_CANDIDATE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "NO_CANDIDATE",
                        "message": "no active replacement candidate in team",
                    }
                },
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": {"code": "INTERNAL_ERROR", "message": str(e)}},
        )
