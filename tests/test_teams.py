"""Tests for team endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_team_success(client: AsyncClient):
    """Test successful team creation."""
    team_data = {
        "team_name": "backend-team",
        "members": [
            {"user_id": "user1", "username": "Alice", "is_active": True},
            {"user_id": "user2", "username": "Bob", "is_active": True},
        ],
    }

    response = await client.post("/team/add", json=team_data)

    assert response.status_code == 201
    data = response.json()
    assert data["team"]["team_name"] == "backend-team"
    assert len(data["team"]["members"]) == 2
    assert data["team"]["members"][0]["username"] == "Alice"
    assert data["team"]["members"][1]["username"] == "Bob"


@pytest.mark.asyncio
async def test_create_team_duplicate(client: AsyncClient):
    """Test creating team with duplicate name."""
    team_data = {
        "team_name": "backend-team",
        "members": [
            {"user_id": "user1", "username": "Alice", "is_active": True},
        ],
    }

    await client.post("/team/add", json=team_data)

    response = await client.post("/team/add", json=team_data)

    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["error"]["code"] == "TEAM_EXISTS"
    assert "already exists" in data["detail"]["error"]["message"]


@pytest.mark.asyncio
async def test_get_team_success(client: AsyncClient, user_headers: dict[str, str]):
    """Test getting team information."""
    team_data = {
        "team_name": "frontend-team",
        "members": [
            {"user_id": "user3", "username": "Charlie", "is_active": True},
            {"user_id": "user4", "username": "Diana", "is_active": False},
        ],
    }
    await client.post("/team/add", json=team_data)

    response = await client.get(
        "/team/get", params={"team_name": "frontend-team"}, headers=user_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert data["team_name"] == "frontend-team"
    assert len(data["members"]) == 2
    assert data["members"][0]["username"] == "Charlie"
    assert data["members"][0]["is_active"] is True
    assert data["members"][1]["username"] == "Diana"
    assert data["members"][1]["is_active"] is False


@pytest.mark.asyncio
async def test_get_team_not_found(client: AsyncClient, user_headers: dict[str, str]):
    """Test getting non-existent team."""
    response = await client.get(
        "/team/get", params={"team_name": "non-existent-team"}, headers=user_headers
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["error"]["code"] == "NOT_FOUND"
    assert "not found" in data["detail"]["error"]["message"]


@pytest.mark.asyncio
async def test_get_team_unauthorized(client: AsyncClient):
    """Test getting team without authentication."""
    response = await client.get("/team/get", params={"team_name": "some-team"})

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_team_with_invalid_token(client: AsyncClient):
    """Test getting team with invalid token."""
    response = await client.get(
        "/team/get",
        params={"team_name": "some-team"},
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
    data = response.json()
    assert data["detail"]["error"]["code"] == "UNAUTHORIZED"
