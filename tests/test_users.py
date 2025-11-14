"""Tests for user endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_set_user_active_status_success(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test setting user active status."""
    team_data = {
        "team_name": "test-team",
        "members": [
            {"user_id": "user1", "username": "Alice", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    response = await client.post(
        "/users/setIsActive",
        json={"user_id": "user1", "is_active": False},
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["user"]["user_id"] == "user1"
    assert data["user"]["username"] == "Alice"
    assert data["user"]["is_active"] is False
    assert data["user"]["team_name"] == "test-team"


@pytest.mark.asyncio
async def test_set_user_active_status_not_found(
    client: AsyncClient, admin_headers: dict[str, str]
):
    """Test setting status for non-existent user."""
    response = await client.post(
        "/users/setIsActive",
        json={"user_id": "non-existent", "is_active": False},
        headers=admin_headers,
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_set_user_active_status_unauthorized(client: AsyncClient):
    """Test setting user status without admin token."""
    response = await client.post(
        "/users/setIsActive", json={"user_id": "user1", "is_active": False}
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_set_user_active_status_with_user_token(
    client: AsyncClient, user_headers: dict[str, str]
):
    """Test setting user status with user token (should fail)."""
    response = await client.post(
        "/users/setIsActive",
        json={"user_id": "user1", "is_active": False},
        headers=user_headers,
    )

    assert response.status_code == 401
    data = response.json()
    assert data["detail"]["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_get_user_reviews_empty(
    client: AsyncClient, user_headers: dict[str, str]
):
    """Test getting reviews for user with no assigned PRs."""
    team_data = {
        "team_name": "test-team",
        "members": [
            {"user_id": "user1", "username": "Alice", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    response = await client.get(
        "/users/getReview", params={"user_id": "user1"}, headers=user_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "user1"
    assert data["pull_requests"] == []


@pytest.mark.asyncio
async def test_get_user_reviews_with_assigned_prs(
    client: AsyncClient, admin_headers: dict[str, str], user_headers: dict[str, str]
):
    """Test getting reviews for user with assigned PRs."""
    team_data = {
        "team_name": "dev-team",
        "members": [
            {"user_id": "author1", "username": "Author", "is_active": True},
            {"user_id": "reviewer1", "username": "Reviewer1", "is_active": True},
            {"user_id": "reviewer2", "username": "Reviewer2", "is_active": True},
        ],
    }
    await client.post("/team/add", json=team_data)

    pr_response = await client.post(
        "/pullRequest/create",
        json={
            "pull_request_id": "pr1",
            "pull_request_name": "Feature X",
            "author_id": "author1",
        },
        headers=admin_headers,
    )

    assert pr_response.status_code == 201
    pr_data = pr_response.json()
    assigned_reviewers = pr_data["pr"]["assigned_reviewers"]

    if "reviewer1" in assigned_reviewers:
        response = await client.get(
            "/users/getReview", params={"user_id": "reviewer1"}, headers=user_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "reviewer1"
        assert len(data["pull_requests"]) == 1
        assert data["pull_requests"][0]["pull_request_id"] == "pr1"
        assert data["pull_requests"][0]["pull_request_name"] == "Feature X"
        assert data["pull_requests"][0]["author_id"] == "author1"
        assert data["pull_requests"][0]["status"] == "OPEN"


@pytest.mark.asyncio
async def test_get_user_reviews_not_found(
    client: AsyncClient, user_headers: dict[str, str]
):
    """Test getting reviews for non-existent user returns empty list."""
    response = await client.get(
        "/users/getReview",
        params={"user_id": "non-existent-user-12345"},
        headers=user_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "non-existent-user-12345"
    assert data["pull_requests"] == []


@pytest.mark.asyncio
async def test_get_user_reviews_unauthorized(client: AsyncClient):
    """Test getting user reviews without authentication."""
    response = await client.get("/users/getReview", params={"user_id": "user1"})

    assert response.status_code == 403
