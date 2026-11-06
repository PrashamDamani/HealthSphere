"""Tests for Medications API endpoints."""
import pytest
from datetime import date, time
from httpx import AsyncClient


class TestMedications:
    """Tests for medication management."""

    async def test_create_medication(self, client: AsyncClient, auth_headers: dict):
        """Test creating a medication."""
        response = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Lisinopril",
            "dosage": "10mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
            "prescribing_provider": "Dr. Smith",
            "indication": "Hypertension",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Lisinopril"
        assert data["dosage"] == "10mg"

    async def test_list_medications(self, client: AsyncClient, auth_headers: dict):
        """Test listing medications."""
        await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Metformin",
            "dosage": "500mg",
            "frequency": "twice_daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        response = await client.get("/api/v1/medications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) >= 1

    async def test_get_medication(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific medication."""
        create_resp = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Atorvastatin",
            "dosage": "20mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        med_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/medications/{med_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Atorvastatin"

    async def test_update_medication(self, client: AsyncClient, auth_headers: dict):
        """Test updating a medication."""
        create_resp = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Aspirin",
            "dosage": "81mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        med_id = create_resp.json()["id"]
        response = await client.patch(f"/api/v1/medications/{med_id}", headers=auth_headers, json={
            "dosage": "100mg",
            "notes": "Increased dose",
        })
        assert response.status_code == 200
        assert response.json()["dosage"] == "100mg"

    async def test_delete_medication(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a medication."""
        create_resp = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Temporary Med",
            "dosage": "10mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        med_id = create_resp.json()["id"]
        response = await client.delete(f"/api/v1/medications/{med_id}", headers=auth_headers)
        assert response.status_code == 204


class TestMedicationSchedules:
    """Tests for medication schedules."""

    async def test_create_schedule(self, client: AsyncClient, auth_headers: dict):
        """Test creating a medication schedule."""
        # First create a medication
        med_resp = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Test Med",
            "dosage": "10mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        med_id = med_resp.json()["id"]

        response = await client.post(f"/api/v1/medications/{med_id}/schedules", headers=auth_headers, json={
            "time_of_day": "08:00",
            "days_of_week": [0, 1, 2, 3, 4, 5, 6],
            "reminder_enabled": True,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["time_of_day"] == "08:00"
        assert data["reminder_enabled"] is True

    async def test_list_schedules(self, client: AsyncClient, auth_headers: dict):
        """Test listing medication schedules."""
        response = await client.get("/api/v1/medications/schedules", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestAdherence:
    """Tests for medication adherence tracking."""

    async def test_log_adherence(self, client: AsyncClient, auth_headers: dict):
        """Test logging medication adherence."""
        med_resp = await client.post("/api/v1/medications", headers=auth_headers, json={
            "name": "Adherence Test",
            "dosage": "10mg",
            "frequency": "daily",
            "route": "oral",
            "start_date": str(date.today()),
        })
        med_id = med_resp.json()["id"]

        response = await client.post(f"/api/v1/medications/{med_id}/adherence", headers=auth_headers, json={
            "taken_at": "2024-01-15T08:00:00Z",
            "status": "taken",
            "notes": "Taken with breakfast",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "taken"

    async def test_get_adherence(self, client: AsyncClient, auth_headers: dict):
        """Test getting adherence records."""
        response = await client.get("/api/v1/medications/adherence", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()

    async def test_get_adherence_stats(self, client: AsyncClient, auth_headers: dict):
        """Test getting adherence statistics."""
        response = await client.get("/api/v1/medications/adherence/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "adherence_rate" in data


class TestPrescriptions:
    """Tests for prescriptions."""

    async def test_create_prescription(self, client: AsyncClient, auth_headers: dict):
        """Test creating a prescription."""
        response = await client.post("/api/v1/medications/prescriptions", headers=auth_headers, json={
            "medication_name": "Amoxicillin",
            "dosage": "500mg",
            "frequency": "three_times_daily",
            "duration_days": 7,
            "quantity": 21,
            "refills": 0,
            "prescribing_provider": "Dr. Johnson",
            "pharmacy": "CVS Pharmacy",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["medication_name"] == "Amoxicillin"
        assert data["quantity"] == 21

    async def test_list_prescriptions(self, client: AsyncClient, auth_headers: dict):
        """Test listing prescriptions."""
        response = await client.get("/api/v1/medications/prescriptions", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()