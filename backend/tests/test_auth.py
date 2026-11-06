"""Tests for Authentication API endpoints."""
import pytest
from httpx import AsyncClient

from app.models.user import User


class TestAuthRegister:
    """Tests for user registration."""

    async def test_register_success(self, client: AsyncClient, test_user_data: dict):
        """Test successful user registration."""
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 201
        data = response.json()
        assert "user" in data
        assert "tokens" in data
        assert data["user"]["email"] == test_user_data["email"]
        assert data["user"]["name"] == test_user_data["name"]
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

    async def test_register_duplicate_email(self, client: AsyncClient, test_user_data: dict):
        """Test registration with duplicate email fails."""
        await client.post("/api/v1/auth/register", json=test_user_data)
        response = await client.post("/api/v1/auth/register", json=test_user_data)
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    async def test_register_invalid_email(self, client: AsyncClient):
        """Test registration with invalid email format."""
        data = {"email": "invalid-email", "password": "TestPass123!", "name": "Test User"}
        response = await client.post("/api/v1/auth/register", json=data)
        assert response.status_code == 422

    async def test_register_short_password(self, client: AsyncClient):
        """Test registration with too short password."""
        data = {"email": "test@example.com", "password": "short", "name": "Test User"}
        response = await client.post("/api/v1/auth/register", json=data)
        assert response.status_code == 422


class TestAuthLogin:
    """Tests for user login."""

    async def test_login_success(self, client: AsyncClient, registered_user: dict):
        """Test successful login."""
        response = await client.post("/api/v1/auth/login", json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "tokens" in data
        assert data["user"]["email"] == registered_user["email"]
        assert "access_token" in data["tokens"]

    async def test_login_invalid_password(self, client: AsyncClient, registered_user: dict):
        """Test login with invalid password."""
        response = await client.post("/api/v1/auth/login", json={
            "email": registered_user["email"],
            "password": "WrongPass123!",
        })
        assert response.status_code == 401
        assert "Invalid email or password" in response.json()["detail"]

    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with non-existent user."""
        response = await client.post("/api/v1/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "TestPass123!",
        })
        assert response.status_code == 401

    async def test_login_unverified_email(self, client: AsyncClient, db_session, test_user_data: dict):
        """Test login with unverified email fails."""
        from app.core.security import get_password_hash
        user = User(
            email=test_user_data["email"],
            password_hash=get_password_hash(test_user_data["password"]),
            name=test_user_data["name"],
            is_verified=False,
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        response = await client.post("/api/v1/auth/login", json={
            "email": test_user_data["email"],
            "password": test_user_data["password"],
        })
        assert response.status_code == 400
        assert "verify your email" in response.json()["detail"].lower()


class TestAuthTokenRefresh:
    """Tests for token refresh."""

    async def test_refresh_token_success(self, client: AsyncClient, registered_user: dict):
        """Test successful token refresh."""
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": registered_user["refresh_token"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "expires_in" in data

    async def test_refresh_token_invalid(self, client: AsyncClient):
        """Test refresh with invalid token."""
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": "invalid-token",
        })
        assert response.status_code == 401


class TestAuthLogout:
    """Tests for logout."""

    async def test_logout_success(self, client: AsyncClient, auth_headers: dict):
        """Test successful logout."""
        response = await client.post("/api/v1/auth/logout", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["message"] == "Successfully logged out"

    async def test_logout_unauthorized(self, client: AsyncClient):
        """Test logout without authentication."""
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 401


class TestAuthMe:
    """Tests for getting current user info."""

    async def test_get_me_success(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test getting current user info."""
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == registered_user["email"]
        assert data["name"] == registered_user["name"]
        assert "id" in data

    async def test_get_me_unauthorized(self, client: AsyncClient):
        """Test getting user info without authentication."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401


class TestAuthPasswordReset:
    """Tests for password reset flow."""

    async def test_forgot_password_success(self, client: AsyncClient, registered_user: dict):
        """Test password reset request."""
        response = await client.post("/api/v1/auth/forgot-password", json={
            "email": registered_user["email"],
        })
        assert response.status_code == 200
        assert "reset link has been sent" in response.json()["message"]

    async def test_forgot_password_nonexistent(self, client: AsyncClient):
        """Test password reset for non-existent email (should not reveal)."""
        response = await client.post("/api/v1/auth/forgot-password", json={
            "email": "nonexistent@example.com",
        })
        assert response.status_code == 200  # Always succeeds to prevent enumeration


class TestAuthEmailVerification:
    """Tests for email verification."""

    async def test_verify_email_invalid_token(self, client: AsyncClient):
        """Test email verification with invalid token."""
        response = await client.post("/api/v1/auth/verify-email", json={
            "token": "invalid-token",
        })
        assert response.status_code == 400

    async def test_resend_verification(self, client: AsyncClient, auth_headers: dict, registered_user: dict):
        """Test resending verification email."""
        response = await client.post("/api/v1/auth/resend-verification", headers=auth_headers)
        assert response.status_code == 200