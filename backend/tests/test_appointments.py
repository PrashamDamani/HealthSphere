"""Tests for Appointments API endpoints."""
import pytest
from datetime import date, datetime, timedelta
from httpx import AsyncClient


class TestAppointments:
    """Tests for appointment management."""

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

    async def _create_doctor(self, client: AsyncClient, auth_headers: dict) -> int:
        """Helper to create a doctor and return its ID."""
        response = await client.post("/api/v1/appointments/doctors", headers=auth_headers, json={
            "name": "Dr. Test Doctor",
            "specialty": "General Practice",
            "clinic_name": "Test Hospital",
            "phone": "+15551234567",
            "email": "doctor@test.com",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def _create_availability(
        self,
        client: AsyncClient,
        auth_headers: dict,
        doctor_id: int,
        appointment_day: date,
        start_time: str,
        end_time: str,
        duration_minutes: int = 30,
        appointment_type: str = "in_person",
    ) -> None:
        response = await client.post(
            f"/api/v1/appointments/doctors/{doctor_id}/availability",
            headers=auth_headers,
            json={
                "day_of_week": appointment_day.weekday(),
                "start_time": start_time,
                "end_time": end_time,
                "duration_minutes": duration_minutes,
                "slot_interval_minutes": 30,
                "appointment_type": appointment_type,
                "is_active": True,
            },
        )
        assert response.status_code == 201

    async def test_create_appointment(self, client: AsyncClient, auth_headers: dict):
        """Test creating an appointment."""
        family_member_id = await self._create_family_member(client, auth_headers)
        doctor_id = await self._create_doctor(client, auth_headers)
        future_date = date.today() + timedelta(days=7)
        await self._create_availability(client, auth_headers, doctor_id, future_date, "10:00", "12:00")
        response = await client.post("/api/v1/appointments", headers=auth_headers, json={
            "family_member_id": family_member_id,
            "doctor_id": doctor_id,
            "appointment_type": "in_person",
            "scheduled_at": f"{future_date}T10:00:00",
            "duration_minutes": 30,
            "reason": "Annual physical examination",
            "notes": "Annual physical",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["family_member_id"] == family_member_id
        assert data["doctor_id"] == doctor_id
        assert data["appointment_type"] == "in_person"
        assert data["reason"] == "Annual physical examination"
        assert data["status"] == "requested"
        assert "id" in data

    async def test_create_appointment_rejects_time_outside_saved_schedule(self, client: AsyncClient, auth_headers: dict):
        family_member_id = await self._create_family_member(client, auth_headers)
        doctor_id = await self._create_doctor(client, auth_headers)
        future_date = date.today() + timedelta(days=7)
        await self._create_availability(client, auth_headers, doctor_id, future_date, "10:00", "11:00")
        response = await client.post("/api/v1/appointments", headers=auth_headers, json={
            "family_member_id": family_member_id,
            "doctor_id": doctor_id,
            "appointment_type": "in_person",
            "scheduled_at": f"{future_date}T11:00:00",
            "duration_minutes": 30,
            "reason": "Outside configured hours",
        })
        assert response.status_code == 409

    async def test_list_appointments(self, client: AsyncClient, auth_headers: dict):
        """Test listing appointments."""
        response = await client.get("/api/v1/appointments", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    async def test_get_appointment(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific appointment."""
        family_member_id = await self._create_family_member(client, auth_headers)
        doctor_id = await self._create_doctor(client, auth_headers)
        future_date = date.today() + timedelta(days=7)
        await self._create_availability(client, auth_headers, doctor_id, future_date, "14:00", "15:00")
        create_resp = await client.post("/api/v1/appointments", headers=auth_headers, json={
            "family_member_id": family_member_id,
            "doctor_id": doctor_id,
            "appointment_type": "in_person",
            "scheduled_at": f"{future_date}T14:00:00",
            "reason": "Dental cleaning consultation",
        })
        assert create_resp.status_code == 201
        appt_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/appointments/{appt_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == appt_id
        assert response.json()["appointment_type"] == "in_person"

    async def test_update_appointment(self, client: AsyncClient, auth_headers: dict):
        """Test updating an appointment."""
        family_member_id = await self._create_family_member(client, auth_headers)
        doctor_id = await self._create_doctor(client, auth_headers)
        future_date = date.today() + timedelta(days=7)
        await self._create_availability(client, auth_headers, doctor_id, future_date, "09:00", "10:00")
        create_resp = await client.post("/api/v1/appointments", headers=auth_headers, json={
            "family_member_id": family_member_id,
            "doctor_id": doctor_id,
            "appointment_type": "in_person",
            "scheduled_at": f"{future_date}T09:00:00",
            "reason": "Follow-up visit",
        })
        assert create_resp.status_code == 201
        appt_id = create_resp.json()["id"]
        response = await client.put(f"/api/v1/appointments/{appt_id}", headers=auth_headers, json={
            "notes": "Bring lab results",
        })
        assert response.status_code == 200
        assert response.json()["notes"] == "Bring lab results"
        assert response.json()["duration_minutes"] == 30

    async def test_delete_appointment(self, client: AsyncClient, auth_headers: dict):
        """Test cancelling an appointment."""
        family_member_id = await self._create_family_member(client, auth_headers)
        doctor_id = await self._create_doctor(client, auth_headers)
        future_date = date.today() + timedelta(days=7)
        await self._create_availability(client, auth_headers, doctor_id, future_date, "11:00", "12:00")
        create_resp = await client.post("/api/v1/appointments", headers=auth_headers, json={
            "family_member_id": family_member_id,
            "doctor_id": doctor_id,
            "appointment_type": "in_person",
            "scheduled_at": f"{future_date}T11:00:00",
            "reason": "Appointment to cancel",
        })
        assert create_resp.status_code == 201
        appt_id = create_resp.json()["id"]
        response = await client.delete(f"/api/v1/appointments/{appt_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["message"] == "Appointment deleted successfully"


class TestAppointmentReminders:
    """Tests for appointment reminders."""

    @pytest.mark.skip(reason="Reminders endpoint not implemented yet")
    async def test_get_reminders(self, client: AsyncClient, auth_headers: dict):
        """Test getting appointment reminders."""
        response = await client.get("/api/v1/appointments/reminders", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestDoctors:
    """Tests for doctor/provider directory."""

    async def _create_doctor(self, client: AsyncClient, auth_headers: dict) -> int:
        """Helper to create a doctor and return its ID."""
        response = await client.post("/api/v1/appointments/doctors", headers=auth_headers, json={
            "name": "Dr. Test Doctor",
            "specialty": "General Practice",
            "clinic_name": "Test Hospital",
            "phone": "+15551234567",
            "email": "doctor@test.com",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def test_list_doctors(self, client: AsyncClient, auth_headers: dict):
        """Test listing doctors."""
        response = await client.get("/api/v1/appointments/doctors", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    async def test_get_doctor(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific doctor."""
        doctor_id = await self._create_doctor(client, auth_headers)
        response = await client.get(f"/api/v1/appointments/doctors/{doctor_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == doctor_id
        assert response.json()["name"] == "Dr. Test Doctor"