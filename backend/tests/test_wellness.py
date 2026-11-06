"""Tests for Wellness API endpoints."""
import pytest
from datetime import date, datetime
from httpx import AsyncClient


class TestVitalSigns:
    """Tests for vital signs tracking."""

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

    async def test_create_vital_sign(self, client: AsyncClient, auth_headers: dict):
        """Test recording a vital sign."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/wellness/vital-signs", headers=auth_headers, json={
            "family_member_id": member_id,
            "vital_type": "heart_rate",
            "value": 72,
            "unit": "bpm",
            "measured_at": datetime.utcnow().isoformat(),
        })
        assert response.status_code == 201
        data = response.json()
        assert data["vital_type"] == "heart_rate"
        assert data["value"] == 72

    async def test_list_vital_signs(self, client: AsyncClient, auth_headers: dict):
        """Test listing vital signs."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/wellness/vital-signs", headers=auth_headers, json={
            "family_member_id": member_id,
            "vital_type": "heart_rate",
            "value": 72,
            "unit": "bpm",
            "measured_at": datetime.utcnow().isoformat(),
        })
        response = await client.get("/api/v1/wellness/vital-signs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_get_vital_sign(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific vital sign."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/wellness/vital-signs", headers=auth_headers, json={
            "family_member_id": member_id,
            "vital_type": "temperature",
            "value": 98.6,
            "unit": "F",
            "measured_at": datetime.utcnow().isoformat(),
        })
        vital_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/wellness/vital-signs/{vital_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["vital_type"] == "temperature"


class TestWellnessLogs:
    """Tests for wellness logs."""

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

    async def test_create_log(self, client: AsyncClient, auth_headers: dict):
        """Test creating a wellness log entry."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/wellness/wellness-logs", headers=auth_headers, json={
            "family_member_id": member_id,
            "log_type": "hydration",
            "value": 8,
            "unit": "glasses",
            "logged_at": datetime.utcnow().isoformat(),
        })
        assert response.status_code == 201
        data = response.json()
        assert data["log_type"] == "hydration"
        assert data["value"] == 8

    async def test_list_logs(self, client: AsyncClient, auth_headers: dict):
        """Test listing wellness logs."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/wellness/wellness-logs", headers=auth_headers, json={
            "family_member_id": member_id,
            "log_type": "sleep",
            "value": 7.5,
            "unit": "hours",
            "logged_at": datetime.utcnow().isoformat(),
        })
        response = await client.get("/api/v1/wellness/wellness-logs", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_get_logs_by_type(self, client: AsyncClient, auth_headers: dict):
        """Test filtering logs by type."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/wellness/wellness-logs", headers=auth_headers, json={
            "family_member_id": member_id,
            "log_type": "sleep",
            "value": 7.5,
            "unit": "hours",
            "logged_at": datetime.utcnow().isoformat(),
        })
        response = await client.get("/api/v1/wellness/wellness-logs?log_type=sleep", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert all(log["log_type"] == "sleep" for log in data["items"])


class TestWellnessStats:
    """Tests for wellness statistics."""

    async def test_get_stats(self, client: AsyncClient, auth_headers: dict):
        """Test getting wellness stats."""
        response = await client.get("/api/v1/wellness/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert set(data) >= {"hydration", "sleep", "activity", "vitals", "period_days"}


class TestVaccinations:
    """Tests for vaccination records."""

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

    async def test_create_vaccination(self, client: AsyncClient, auth_headers: dict):
        """Test creating a vaccination record."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/wellness/vaccinations", headers=auth_headers, json={
            "family_member_id": member_id,
            "vaccine_name": "Influenza",
            "date_administered": str(date.today()),
            "dose_number": 1,
            "lot_number": "FLU2024-001",
            "provider": "Health Center",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["vaccine_name"] == "Influenza"

    async def test_list_vaccinations(self, client: AsyncClient, auth_headers: dict):
        """Test listing vaccinations."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/wellness/vaccinations", headers=auth_headers, json={
            "family_member_id": member_id,
            "vaccine_name": "Influenza",
            "date_administered": str(date.today()),
            "dose_number": 1,
            "lot_number": "FLU2024-001",
            "provider": "Health Center",
        })
        response = await client.get("/api/v1/wellness/vaccinations", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestScreenings:
    """Tests for health screenings."""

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

    async def test_create_screening(self, client: AsyncClient, auth_headers: dict):
        """Test creating a screening record."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/wellness/screenings", headers=auth_headers, json={
            "family_member_id": member_id,
            "screening_name": "Mammogram",
            "screening_type": "cancer_screening",
            "date_performed": str(date.today()),
            "result": "normal",
            "provider": "Imaging Center",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["screening_name"] == "Mammogram"

    async def test_list_screenings(self, client: AsyncClient, auth_headers: dict):
        """Test listing screenings."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/wellness/screenings", headers=auth_headers, json={
            "family_member_id": member_id,
            "screening_name": "Mammogram",
            "screening_type": "cancer_screening",
            "date_performed": str(date.today()),
            "result": "normal",
            "provider": "Imaging Center",
        })
        response = await client.get("/api/v1/wellness/screenings", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()