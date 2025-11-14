from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.db.models import PullRequest, Status


class PullRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        pull_request_id: str,
        pull_request_name: str,
        author_id: str,
        assigned_reviewers: list[str],
    ) -> PullRequest:
        """
        Create a new pull request in the database.

        Args:
            pull_request_id (str): Unique identifier for the pull request.
            pull_request_name (str): Name/title of the pull request.
            author_id (str): Identifier of the user who created the pull request.
            assigned_reviewers (list[str]): List of assigned reviewers' IDs.

        Returns:
            PullRequest: The created PullRequest object.
        """
        reviewers_string = ";".join(assigned_reviewers)
        new_pr = PullRequest(
            pull_request_id=pull_request_id,
            pull_request_name=pull_request_name,
            author_id=author_id,
            status=Status.OPEN,
            assigned_reviewers=reviewers_string,
        )
        self.session.add(new_pr)
        await self.session.commit()
        await self.session.refresh(new_pr)
        return new_pr

    async def get_by_id(self, pull_request_id: str) -> PullRequest | None:
        """
        Retrieve a pull request by its unique identifier.

        Args:
            pull_request_id (str): Unique identifier for the pull request.

        Returns:
            PullRequest | None: The PullRequest object if found, otherwise None.
        """
        result = await self.session.execute(
            select(PullRequest).where(PullRequest.pull_request_id == pull_request_id)
        )
        return result.scalars().first()

    async def change_merged_status(
        self, pull_request_id: str, is_merged: bool
    ) -> PullRequest | None:
        """
        Change the merged status of a pull request.

        Args:
            pull_request_id (str): Unique identifier for the pull request.
            is_merged (bool): True to mark as merged, False to mark as open.

        Returns:
            PullRequest | None: The updated PullRequest object if found, otherwise None.
        """
        pr = await self.get_by_id(pull_request_id)

        if pr is None:
            return None

        if is_merged:
            pr.status = Status.MERGED
            pr.mergedAt = datetime.now()
        else:
            pr.status = Status.OPEN
            pr.mergedAt = None

        await self.session.commit()
        await self.session.refresh(pr)
        return pr

    async def reassign_reviewers(
        self, pull_request_id: str, assigned_reviewers: list[str]
    ) -> PullRequest | None:
        """
        Reassign reviewers to a pull request.

        Args:
            pull_request_id (str): Unique identifier for the pull request.
            assigned_reviewers (list[str]): New list of assigned reviewers' IDs.

        Returns:
            PullRequest | None: The updated PullRequest object if found, otherwise None.
        """
        pr = await self.get_by_id(pull_request_id)
        if pr:
            reviewers_string = ";".join(assigned_reviewers)
            pr.assigned_reviewers = reviewers_string
            await self.session.commit()
            await self.session.refresh(pr)
            return pr
        return None
