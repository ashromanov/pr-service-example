import random

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.db.models import PullRequest, Status, User
from src.db.repositories.pr_repository import PullRequestRepository
from src.db.repositories.user_repository import UserRepository


class PullRequestService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.pr_repo = PullRequestRepository(session)
        self.user_repo = UserRepository(session)

    async def create_pr(
        self, pull_request_id: str, pull_request_name: str, author_id: str
    ) -> PullRequest:
        """Create a new PR and automatically assign up to 2 reviewers from author's team."""
        existing_pr = await self.pr_repo.get_by_id(pull_request_id)
        if existing_pr:
            raise ValueError("PR_EXISTS")

        author = await self.user_repo.get_by_id(author_id)
        if not author:
            raise ValueError("NOT_FOUND")

        result = await self.session.execute(
            select(User).where(
                User.team_name == author.team_name,
                User.user_id != author_id,
                User.is_active,
            )
        )
        potential_reviewers = result.scalars().all()

        selected_reviewers = random.sample(
            potential_reviewers, min(2, len(potential_reviewers))
        )
        reviewer_ids = [reviewer.user_id for reviewer in selected_reviewers]

        return await self.pr_repo.add(
            pull_request_id, pull_request_name, author_id, reviewer_ids
        )

    async def merge_pr(self, pull_request_id: str) -> PullRequest:
        """Mark PR as MERGED (idempotent operation)."""
        pr = await self.pr_repo.get_by_id(pull_request_id)
        if not pr:
            raise ValueError("NOT_FOUND")

        if pr.status == Status.MERGED:
            return pr

        updated_pr = await self.pr_repo.change_merged_status(pull_request_id, True)
        if not updated_pr:
            raise ValueError("UPDATE_FAILED")
        return updated_pr

    async def reassign_reviewer(
        self, pull_request_id: str, old_reviewer_id: str
    ) -> tuple[PullRequest, str]:
        """Reassign a specific reviewer to another from their team."""
        pr = await self.pr_repo.get_by_id(pull_request_id)
        if not pr:
            raise ValueError("NOT_FOUND")

        if pr.status == Status.MERGED:
            raise ValueError("PR_MERGED")

        current_reviewers = (
            pr.assigned_reviewers.split(";") if pr.assigned_reviewers else []
        )
        if old_reviewer_id not in current_reviewers:
            raise ValueError("NOT_ASSIGNED")

        old_reviewer = await self.user_repo.get_by_id(old_reviewer_id)
        if not old_reviewer:
            raise ValueError("NOT_FOUND")

        author_id = pr.author_id

        result = await self.session.execute(
            select(User).where(
                User.team_name == old_reviewer.team_name,
                User.user_id != author_id,
                User.user_id != old_reviewer_id,
                User.is_active,
            )
        )
        potential_reviewers = result.scalars().all()

        available_reviewers = [
            reviewer
            for reviewer in potential_reviewers
            if reviewer.user_id not in current_reviewers
        ]

        if not available_reviewers:
            raise ValueError("NO_CANDIDATE")

        new_reviewer = random.choice(available_reviewers)
        new_reviewer_id = new_reviewer.user_id

        updated_reviewers = [
            new_reviewer_id if r == old_reviewer_id else r for r in current_reviewers
        ]

        updated_pr = await self.pr_repo.reassign_reviewers(
            pull_request_id, updated_reviewers
        )
        if not updated_pr:
            raise ValueError("UPDATE_FAILED")
        return updated_pr, new_reviewer_id

    async def get_user_reviews(self, user_id: str) -> list[PullRequest]:
        """Get all PRs where user is assigned as reviewer."""
        result = await self.session.execute(
            select(PullRequest).where(PullRequest.assigned_reviewers.contains(user_id))
        )
        all_prs = result.scalars().all()

        user_prs = []
        for pr in all_prs:
            if pr.assigned_reviewers:
                reviewers = pr.assigned_reviewers.split(";")
                if user_id in reviewers:
                    user_prs.append(pr)

        return user_prs
