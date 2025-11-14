from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ErrorCode(str, Enum):
    """
    Enumeration of possible error codes.

    TEAM_EXISTS ("TEAM_EXISTS"): Team with the given name already exists.
    PR_EXISTS ("PR_EXISTS"): Pull request with the given ID already exists.
    PR_MERGED ("PR_MERGED"): Pull request has already been merged.
    NOT_ASSIGNED ("NOT_ASSIGNED"): No reviewers are currently assigned to the pull request.
    NO_CANDIDATE ("NO_CANDIDATE"): No eligible candidates found for reviewer assignment.
    NOT_FOUND ("NOT_FOUND"): Requested resource (team, user, or pull request) not found.
    """

    TEAM_EXISTS = "TEAM_EXISTS"
    PR_EXISTS = "PR_EXISTS"
    PR_MERGED = "PR_MERGED"
    NOT_ASSIGNED = "NOT_ASSIGNED"
    NO_CANDIDATE = "NO_CANDIDATE"
    NOT_FOUND = "NOT_FOUND"


class ErrorDetail(BaseModel):
    """
    Model for error details.

    Attributes:
        code (ErrorCode): The error code.
        message (str): A descriptive error message.
    """

    code: ErrorCode
    message: str


class ErrorResponse(BaseModel):
    """
    Model for API error responses.

    Attributes:
        error (ErrorDetail): The error details.
    """

    error: ErrorDetail


class TeamMember(BaseModel):
    """
    Model representing a team member.

    Attributes:
        user_id (str): Unique identifier for the user.
        username (str): Username of the user.
        is_active (bool): Active status of the user.
    """

    user_id: str
    username: str
    is_active: bool


class Team(BaseModel):
    """
    Model representing a team.

    Attributes:
        team_name (str): Name of the team.
        members (List[TeamMember]): List of team members.
    """

    team_name: str
    members: list[TeamMember]


class User(BaseModel):
    """
    Model representing a user.

    Attributes:
        user_id (str): Unique identifier for the user.
        username (str): Username of the user.
        team_name (str): Name of the team the user belongs to.
        is_active (bool): Active status of the user.
    """

    user_id: str
    username: str
    team_name: str
    is_active: bool


class PullRequestStatus(str, Enum):
    """
    Enumeration of pull request statuses.

    OPEN ("OPEN"): Pull request is open and pending review.
    MERGED ("MERGED"): Pull request has been merged.
    """

    OPEN = "OPEN"
    MERGED = "MERGED"


class PullRequest(BaseModel):
    """
    Model representing a pull request with all details.

    Attributes:
        pull_request_id (str): Unique identifier for the PR.
        pull_request_name (str): Name of the PR.
        author_id (str): User ID of the PR author.
        status (PullRequestStatus): Current status of the PR.
        assigned_reviewers (List[str]): List of user IDs assigned as reviewers (0..2).
        created_at (datetime | None): Timestamp when the PR was created.
        merged_at (datetime | None): Timestamp when the PR was merged.
    """

    model_config = {"populate_by_name": True}

    pull_request_id: str
    pull_request_name: str
    author_id: str
    status: PullRequestStatus
    assigned_reviewers: list[str] = Field(
        description="user_id назначенных ревьюверов (0..2)", default_factory=list
    )
    created_at: datetime | None = Field(None, alias="createdAt")
    merged_at: datetime | None = Field(None, alias="mergedAt")


class PullRequestShort(BaseModel):
    """
    Model representing a pull request with minimal details.

    Attributes:
        pull_request_id (str): Unique identifier for the PR.
        pull_request_name (str): Name of the PR.
        author_id (str): User ID of the PR author.
        status (PullRequestStatus): Current status of the PR.
    """

    pull_request_id: str
    pull_request_name: str
    author_id: str
    status: PullRequestStatus


# ========== Request models ==========


class CreateTeamRequest(Team):
    """
    Request model for creating a team.
    """

    pass


class SetUserIsActiveRequest(BaseModel):
    """
    Request model for setting user's active status.

    Attributes:
        user_id (str): Unique identifier for the user.
        is_active (bool): Active status to set for the user.
    """

    user_id: str
    is_active: bool


class CreatePullRequestRequest(BaseModel):
    """
    Request model for creating a pull request.

    Attributes:
        pull_request_id (str): Unique identifier for the PR.
        pull_request_name (str): Name of the PR.
        author_id (str): User ID of the PR author.
    """

    pull_request_id: str
    pull_request_name: str
    author_id: str


class MergePullRequestRequest(BaseModel):
    """
    Request model for merging a pull request.

    Attributes:
        pull_request_id (str): Unique identifier for the PR.
    """

    pull_request_id: str


class ReassignPullRequestRequest(BaseModel):
    """
    Request model for reassigning a pull request reviewer.

    Attributes:
        pull_request_id (str): Unique identifier for the PR.
        old_user_id (str): User ID of the reviewer to be replaced.
    """

    model_config = {"populate_by_name": True}

    pull_request_id: str
    old_user_id: str = Field(alias="old_reviewer_id")


# ========== Response models ==========


class CreateTeamResponse(BaseModel):
    """
    Response model for creating a team.

    Attributes:
        team (Team): The created Team object.
    """

    team: Team


class SetUserIsActiveResponse(BaseModel):
    """
    Response model for setting user's active status.

    Attributes:
        user (User): The updated User object.
    """

    user: User


class CreatePullRequestResponse(BaseModel):
    """
    Response model for creating a pull request.

    Attributes:
        pr (PullRequest): The created PullRequest object.
    """

    pr: PullRequest


class MergePullRequestResponse(BaseModel):
    """
    Response model for merging a pull request.

    Attributes:
        pr (PullRequest): The merged PullRequest object.
    """

    pr: PullRequest


class ReassignPullRequestResponse(BaseModel):
    """
    Response model for reassigning a pull request reviewer.

    Attributes:
        pr (PullRequest): The updated PullRequest object.
        replaced_by (str): User ID of the new reviewer.
    """

    pr: PullRequest
    replaced_by: str = Field(description="user_id нового ревьювера")


class GetUserReviewsResponse(BaseModel):
    """
    Response model for getting user's review assignments.

    Attributes:
        user_id (str): Unique identifier for the user.
        pull_requests (List[PullRequestShort]): List of pull requests assigned to the user for review.
    """

    user_id: str
    pull_requests: list[PullRequestShort]


# ========== Query parameter models ==========


class TeamNameQueryParams(BaseModel):
    """
    Query parameters for team name.

    Attributes:
        team_name (str): Unique name of the team.
    """

    team_name: str = Field(description="Уникальное имя команды")


class UserIdQueryParams(BaseModel):
    """
    Query parameters for user ID.
    """

    user_id: str = Field(description="Идентификатор пользователя")
