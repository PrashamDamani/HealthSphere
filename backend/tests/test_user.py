"""Tests for User API endpoints."""
import json
import pytest
from httpx import AsyncClient


class TestUserProfile:
    """Tests for user profile management."""

    async def test_get_profile(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test getting user profile."""
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == registered_user["email"]
        assert data["name"] == registered_user["name"]

    async def test_update_profile(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test updating user profile."""
        response = await client.patch("/api/v1/users/me", headers=auth_headers, json={
            "name": "Updated Name",
            "phone": "+15551234567",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["phone"] == "+15551234567"

    async def test_update_profile_unauthorized(self, client: AsyncClient):
        """Test updating profile without authentication."""
        response = await client.patch("/api/v1/users/me", json={"name": "Test"})
        assert response.status_code == 401


class TestUserSettings:
    """Tests for user settings."""

    async def test_get_settings(self, client: AsyncClient, auth_headers: dict):
        """Test getting user settings."""
        response = await client.get("/api/v1/users/me/settings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "timezone" in data
        assert "language" in data

    async def test_update_settings(self, client: AsyncClient, auth_headers: dict):
        """Test updating user settings."""
        response = await client.patch("/api/v1/users/me/settings", headers=auth_headers, json={
            "timezone": "America/New_York",
            "language": "es",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["timezone"] == "America/New_York"
        assert data["language"] == "es"


class TestUserPassword:
    """Tests for password change."""

    async def test_change_password_success(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test successful password change."""
        response = await client.post("/api/v1/users/me/password", headers=auth_headers, json={
            "current_password": registered_user["password"],
            "new_password": "NewPass123!",
            "confirm_password": "NewPass123!",
        })
        assert response.status_code == 200
        assert "password changed" in response.json()["message"].lower()

    async def test_change_password_wrong_current(self, client: AsyncClient, auth_headers: dict):
        """Test password change with wrong current password."""
        response = await client.post("/api/v1/users/me/password", headers=auth_headers, json={
            "current_password": "WrongPass123!",
            "new_password": "NewPass123!",
            "confirm_password": "NewPass123!",
        })
        assert response.status_code == 400

    async def test_change_password_mismatch(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test password change with mismatched confirmation."""
        response = await client.post("/api/v1/users/me/password", headers=auth_headers, json={
            "current_password": registered_user["password"],
            "new_password": "NewPass123!",
            "confirm_password": "DifferentPass123!",
        })
        assert response.status_code == 400


class TestUserSessions:
    """Tests for session management."""

    async def test_get_sessions(self, client: AsyncClient, auth_headers: dict):
        """Test getting active sessions."""
        response = await client.get("/api/v1/users/me/sessions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert isinstance(data["items"], list)

    async def test_revoke_session(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test revoking a session."""
        # First get sessions
        response = await client.get("/api/v1/users/me/sessions", headers=auth_headers)
        sessions = response.json()["items"]
        if sessions:
            session_id = sessions[0]["id"]
            response = await client.delete(f"/api/v1/users/me/sessions/{session_id}", headers=auth_headers)
            assert response.status_code == 200

    async def test_revoke_all_sessions(self, client: AsyncClient, auth_headers: dict):
        """Test revoking all sessions."""
        response = await client.delete("/api/v1/users/me/sessions", headers=auth_headers)
        assert response.status_code == 200


class TestUserDeletion:
    """Tests for account deletion."""

    async def test_delete_account(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test account deletion."""
        response = await client.request(
            "DELETE",
            "/api/v1/users/me",
            headers={**auth_headers, "Content-Type": "application/json"},
            content=json.dumps({
                "password": registered_user["password"],
                "confirm": True,
            }),
        )
        assert response.status_code == 200