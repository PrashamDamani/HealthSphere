"""Tests for Family API endpoints."""
import pytest
from httpx import AsyncClient


class TestFamilyMembers:
    """Tests for family member management."""

    async def test_create_family_member(self, client: AsyncClient, auth_headers: dict):
        """Test adding a family member."""
        response = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Jane Doe",
            "family_relationship": "spouse",
            "date_of_birth": "1990-05-15",
            "gender": "female",
            "phone": "+15551234567",
            "email": "jane@example.com",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Jane Doe"
        assert data["family_relationship"] == "spouse"

    async def test_list_family_members(self, client: AsyncClient, auth_headers: dict):
        """Test listing family members."""
        response = await client.get("/api/v1/family/members", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_get_family_member(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific family member."""
        create_resp = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Child One",
            "family_relationship": "child",
            "date_of_birth": "2015-03-10",
            "gender": "male",
        })
        member_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/family/members/{member_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Child One"

    async def test_update_family_member(self, client: AsyncClient, auth_headers: dict):
        """Test updating a family member."""
        create_resp = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Parent",
            "family_relationship": "parent",
            "date_of_birth": "1960-01-01",
            "gender": "male",
        })
        member_id = create_resp.json()["id"]
        response = await client.patch(f"/api/v1/family/members/{member_id}", headers=auth_headers, json={
            "phone": "+15559876543",
        })
        assert response.status_code == 200
        assert response.json()["phone"] == "+15559876543"

    async def test_delete_family_member(self, client: AsyncClient, auth_headers: dict):
        """Test removing a family member."""
        create_resp = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Temporary Member",
            "family_relationship": "other",
            "date_of_birth": "1980-01-01",
            "gender": "other",
        })
        member_id = create_resp.json()["id"]
        response = await client.delete(f"/api/v1/family/members/{member_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["message"] == "Family member deleted successfully"


class TestFamilyInvitations:
    """Tests for family invitations."""

    async def test_create_invitation(self, client: AsyncClient, auth_headers: dict):
        """Test sending a family invitation."""
        response = await client.post("/api/v1/family/invitations", headers=auth_headers, json={
            "email": "invite@example.com",
            "role": "member",
            "permissions": ["view_records", "manage_appointments"],
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "invite@example.com"
        assert "token" in data

    async def test_list_invitations(self, client: AsyncClient, auth_headers: dict):
        """Test listing family invitations."""
        response = await client.get("/api/v1/family/invitations", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestFamilyPermissions:
    """Tests for family permissions."""

    async def test_get_permissions(self, client: AsyncClient, auth_headers: dict):
        """Test getting family permissions."""
        response = await client.get("/api/v1/family/permissions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "permissions" in data

    async def test_update_permissions(self, client: AsyncClient, auth_headers: dict):
        """Test updating family permissions."""
        # First create a member
        create_resp = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Test Member",
            "family_relationship": "spouse",
            "date_of_birth": "1990-01-01",
            "gender": "female",
        })
        member_id = create_resp.json()["id"]

        response = await client.patch(f"/api/v1/family/members/{member_id}/permissions", headers=auth_headers, json={
            "permissions": ["view_records", "manage_medications", "view_appointments"],
        })
        assert response.status_code == 200
        assert "view_medications" not in response.json()["permissions"]


class TestFamilyDashboard:
    """Tests for family dashboard."""

    async def test_get_dashboard(self, client: AsyncClient, auth_headers: dict):
        """Test getting family dashboard."""
        response = await client.get("/api/v1/family/dashboard", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert "upcoming_appointments" in data