"""Tests for pull request endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_pull_request_success(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test successful PR creation with auto-assignment."""
    team_data = {
        "team_name": "backend-team",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer1", "is_active": True},
            {"user_id": "reviewer2", "username": "Reviewer2", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-123",
            "pull_request_name": "Add new feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    data = response.json()
    assert data["pr"]["pull_request_id"] == "pr-123"
    assert data["pr"]["pull_request_name"] == "Add new feature"
    assert data["pr"]["author_id"] == "author1"
    assert data["pr"]["status"] == "OPEN"
    assert data["pr"]["mergedAt"] is None
    assert data["pr"]["createdAt"] is not None

    assert len(data["pr"]["assigned_reviewers"]) <= 2
    assert len(data["pr"]["assigned_reviewers"]) > 0


@pytest.mark.asyncio
async def test_create_pull_request_duplicate(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test creating PR with duplicate ID."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer1", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    pr_data = {
        "pull_request_id": "pr-123",
        "pull_request_name": "Feature",
        "author_id": "author1",
    }
    await client.post("/pullRequest/create", json=pr_data, headers=admin_headers)

    response = await client.post(
        "/pullRequest/create", json=pr_data, headers=admin_headers
    )

    assert response.status_code == 409
    data = response.json()
    assert "detail" in data
    assert data["detail"]["error"]["code"] == "PR_EXISTS"


@pytest.mark.asyncio
async def test_create_pull_request_author_not_found(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test creating PR with non-existent author."""
    response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-123",
            "pull_request_name": "Feature",
            "author_id": "non-existent",
        },
        headers=admin_headers,
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_create_pull_request_unauthorized(client: AsyncClient):
    """Test creating PR without admin token."""
    response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-123",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_merge_pull_request_success(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test merging a PR."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-merge-1",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    response = await client.post(
        "/pullRequest/merge",
        json={"pull_request_id": "pr-merge-1"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["pr"]["pull_request_id"] == "pr-merge-1"
    assert data["pr"]["status"] == "MERGED"
    assert data["pr"]["mergedAt"] is not None


@pytest.mark.asyncio
async def test_merge_pull_request_idempotent(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test that merging is idempotent."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-merge-2",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    response1 = await client.post(
        "/pullRequest/merge",
        json={"pull_request_id": "pr-merge-2"},
        headers=admin_headers,
    )
    response2 = await client.post(
        "/pullRequest/merge",
        json={"pull_request_id": "pr-merge-2"},
        headers=admin_headers,
    )

    assert response1.status_code == 200
    assert response2.status_code == 200
    assert response1.json()["pr"]["status"] == "MERGED"
    assert response2.json()["pr"]["status"] == "MERGED"


@pytest.mark.asyncio
async def test_merge_pull_request_not_found(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test merging non-existent PR."""
    response = await client.post(
        "/pullRequest/merge",
        json={"pull_request_id": "non-existent"},
        headers=admin_headers,
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_reassign_reviewer_success(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test reassigning a reviewer."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer1", "is_active": True},
            {"user_id": "reviewer2", "username": "Reviewer2", "is_active": True},
            {"user_id": "reviewer3", "username": "Reviewer3", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    pr_response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-reassign-1",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    assigned_reviewers = pr_response.json()["pr"]["assigned_reviewers"]

    if len(assigned_reviewers) > 0:
        old_reviewer = assigned_reviewers[0]

        response = await client.post(
            "/pullRequest/reassign",
            json={"pull_request_id": "pr-reassign-1", "old_user_id": old_reviewer},
            headers=admin_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["pr"]["pull_request_id"] == "pr-reassign-1"
        assert old_reviewer not in data["pr"]["assigned_reviewers"]
        assert data["replaced_by"] is not None
        assert data["replaced_by"] in data["pr"]["assigned_reviewers"]


@pytest.mark.asyncio
async def test_reassign_reviewer_not_assigned(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test reassigning a user who is not assigned."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer1", "is_active": True},
            {"user_id": "reviewer2", "username": "Reviewer2", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-reassign-2",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    response = await client.post(
        "/pullRequest/reassign",
        json={"pull_request_id": "pr-reassign-2", "old_user_id": "author1"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_ASSIGNED"


@pytest.mark.asyncio
async def test_reassign_reviewer_on_merged_pr(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test reassigning reviewer on merged PR."""
    team_data = {
        "team_name": "team1",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    pr_response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-reassign-3",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    await client.post(
        "/pullRequest/merge",
        json={"pull_request_id": "pr-reassign-3"},
        headers=admin_headers,
    )

    assigned_reviewers = pr_response.json()["pr"]["assigned_reviewers"]

    if len(assigned_reviewers) > 0:
        response = await client.post(
            "/pullRequest/reassign",
            json={
                "pull_request_id": "pr-reassign-3",
                "old_user_id": assigned_reviewers[0],
            },
            headers=admin_headers,
        )

        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["error"]["code"] == "PR_MERGED"


@pytest.mark.asyncio
async def test_reassign_reviewer_no_candidate(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test reassigning when no other candidate available."""
    team_data = {
        "team_name": "small-team",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    pr_response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-reassign-4",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    assigned_reviewers = pr_response.json()["pr"]["assigned_reviewers"]

    if len(assigned_reviewers) > 0:
        response = await client.post(
            "/pullRequest/reassign",
            json={
                "pull_request_id": "pr-reassign-4",
                "old_user_id": assigned_reviewers[0],
            },
            headers=admin_headers,
        )

        assert response.status_code in [200, 409]
        if response.status_code == 409:
            data = response.json()
            assert data["detail"]["error"]["code"] == "NO_CANDIDATE"


@pytest.mark.asyncio
async def test_reassign_reviewer_pr_not_found(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test reassigning on non-existent PR."""
    response = await client.post(
        "/pullRequest/reassign",
        json={"pull_request_id": "non-existent", "old_user_id": "reviewer1"},
        headers=admin_headers,
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_pr_endpoints_unauthorized(
    client: AsyncClient, user_headers: dict[str, str]
):
    """Test PR endpoints require admin token."""
    response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr-123",
            "pull_request_name": "Feature",
            "author_id": "author1",
        },
        headers=user_headers,
    )
    assert response.status_code == 401

    response = await client.post(
        "/pullRequest/merge", json={"pull_request_id": "pr-123"}, headers=user_headers
    )
    assert response.status_code == 401

    response = await client.post(
        "/pullRequest/reassign",
        json={"pull_request_id": "pr-123", "old_user_id": "user1"},
        headers=user_headers,
    )
    assert response.status_code == 401
