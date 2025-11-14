import enum
from datetime import datetime

from sqlalchemy import BOOLEAN, TEXT, TIMESTAMP, Enum, ForeignKey
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func

### ========= Base ========= ###


class Base(AsyncAttrs, DeclarativeBase):
    pass


### ========= User ========= ###


class User(Base):
    """
    User Model

    Attributes:
        user_id (str): Unique identifier for the user.
        username (str): Username of the user.
        team_name (str): Name of the team the user belongs to.
        is_active (bool): Indicates if the user is active.
    """

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(TEXT, primary_key=True)
    username: Mapped[str] = mapped_column(TEXT)
    team_name: Mapped[str] = mapped_column(TEXT, ForeignKey("teams.team_name"))
    is_active: Mapped[bool] = mapped_column(BOOLEAN)

    # Team access
    team: Mapped["Team"] = relationship("Team", back_populates="members")

    def __repr__(self) -> str:
        return f"User(user_id={self.user_id}, username={self.username}, team_name={self.team_name}, is_active={self.is_active})"


### ========= Team ========= ###


class Team(Base):
    """
    Team Model

    Attributes:
        team_name (str): Unique name of the team.
        members (list[User]): List of users who are members of the team.
    """

    __tablename__ = "teams"

    team_name: Mapped[str] = mapped_column(TEXT, primary_key=True)

    # Members access
    members: Mapped[list["User"]] = relationship(
        "User", back_populates="team", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Team(team_name={self.team_name})"


### ========= PullRequest ========= ###


class Status(enum.Enum):
    """
    Pull Request Status Enum
    """

    OPEN = "OPEN"
    MERGED = "MERGED"


class PullRequest(Base):
    """
    Pull Request Model

    Attributes:
        pull_request_id (str): Unique identifier for the pull request.
        pull_request_name (str): Name/title of the pull request.
        author_id (str): Identifier of the user who created the pull request.
        status (Status): Current status of the pull request (OPEN or MERGED).
        assigned_reviewers (str): Comma-separated list of assigned reviewers' IDs.
        createdAt (datetime): Timestamp when the pull request was created.
        mergedAt (datetime | None): Timestamp when the pull request was merged, None if not merged.
    """

    __tablename__ = "pull_requests"

    pull_request_id: Mapped[str] = mapped_column(TEXT, primary_key=True)
    pull_request_name: Mapped[str] = mapped_column(TEXT)
    author_id: Mapped[str] = mapped_column(TEXT, ForeignKey("users.user_id"))
    status: Mapped[Status] = mapped_column(Enum(Status))
    assigned_reviewers: Mapped[str] = mapped_column(TEXT)
    createdAt: Mapped[datetime] = mapped_column(
        TIMESTAMP, nullable=True, default=func.now()
    )
    mergedAt: Mapped[datetime | None] = mapped_column(
        TIMESTAMP, nullable=True, default=None
    )
