"""Tests for Notifications API endpoints."""
import pytest
from httpx import AsyncClient


class TestNotifications:
    """Tests for notification management."""

    async def _create_family_member(self, client: AsyncClient, auth_headers: dict) -> int:
        """Helper to create a family member and return its ID."""
        response = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Test Member",
            "family_relationship": "spouse",
            "date_of_birth": "1990-05-15",
            "gender": "female",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def test_list_notifications(self, client: AsyncClient, auth_headers: dict):
        """Test listing notifications."""
        response = await client.get("/api/v1/notifications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "notifications" in data
        assert isinstance(data["notifications"], list)

    async def test_get_notification(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific notification - requires creating one first."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/notifications", headers=auth_headers, json={
            "family_member_id": member_id,
            "notification_type": "test",
            "title": "Test Notification",
            "message": "Test message",
            "channel": "in_app",
        })
        notif_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/notifications/{notif_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == notif_id

    async def test_mark_as_read(self, client: AsyncClient, auth_headers: dict):
        """Test marking a notification as read."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/notifications", headers=auth_headers, json={
            "family_member_id": member_id,
            "notification_type": "test",
            "title": "Test Notification",
            "message": "Test message",
            "channel": "in_app",
        })
        notif_id = create_resp.json()["id"]
        response = await client.put(f"/api/v1/notifications/{notif_id}", headers=auth_headers, json={
            "is_read": True,
        })
        assert response.status_code == 200
        assert response.json()["is_read"] is True

    async def test_mark_all_as_read(self, client: AsyncClient, auth_headers: dict):
        """Test marking all notifications as read."""
        response = await client.post("/api/v1/notifications/mark-all-read", headers=auth_headers, json={})
        assert response.status_code == 200
        assert "marked" in response.json()["message"].lower()

    async def test_delete_notification(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a notification."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/notifications", headers=auth_headers, json={
            "family_member_id": member_id,
            "notification_type": "test",
            "title": "Test Notification",
            "message": "Test message",
            "channel": "in_app",
        })
        notif_id = create_resp.json()["id"]
        response = await client.delete(f"/api/v1/notifications/{notif_id}", headers=auth_headers)
        assert response.status_code == 200


class TestNotificationPreferences:
    """Tests for notification preferences."""

    async def _create_family_member(self, client: AsyncClient, auth_headers: dict) -> int:
        """Helper to create a family member and return its ID."""
        response = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Test Member",
            "family_relationship": "spouse",
            "date_of_birth": "1990-05-15",
            "gender": "female",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def test_get_preferences(self, client: AsyncClient, auth_headers: dict):
        """Test getting notification preferences."""
        response = await client.get("/api/v1/notifications/preferences", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    async def test_create_preference(self, client: AsyncClient, auth_headers: dict):
        """Test creating a notification preference."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/notifications/preferences", headers=auth_headers, json={
            "family_member_id": member_id,
            "notification_type": "appointment",
            "channel": "email",
            "enabled": True,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["notification_type"] == "appointment"
        assert data["channel"] == "email"

    async def test_update_preferences(self, client: AsyncClient, auth_headers: dict):
        """Test updating notification preferences."""
        member_id = await self._create_family_member(client, auth_headers)
        # Create a preference first
        create_resp = await client.post("/api/v1/notifications/preferences", headers=auth_headers, json={
            "family_member_id": member_id,
            "notification_type": "appointment",
            "channel": "email",
            "enabled": True,
        })
        pref_id = create_resp.json()["id"]
        response = await client.put(f"/api/v1/notifications/preferences/{pref_id}", headers=auth_headers, json={
            "enabled": False,
        })
        assert response.status_code == 200
        assert response.json()["enabled"] is False


class TestNotificationTemplates:
    """Tests for notification templates (admin only)."""

    async def test_list_templates(self, client: AsyncClient, auth_headers: dict):
        """Test listing notification templates - requires admin."""
        response = await client.get("/api/v1/notifications/templates", headers=auth_headers)
        # Regular user should get 403
        assert response.status_code in [200, 403]

    async def test_get_template(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific template - requires admin."""
        response = await client.get("/api/v1/notifications/templates/1", headers=auth_headers)
        assert response.status_code in [200, 403, 404]


class TestNotificationStats:
    """Tests for notification statistics."""

    async def test_get_stats(self, client: AsyncClient, auth_headers: dict):
        """Test getting notification statistics."""
        response = await client.get("/api/v1/notifications/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_notifications" in data
        assert "unread_count" in data