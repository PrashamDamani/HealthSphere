"""Tests for Medical Records API endpoints."""
import pytest
from datetime import date
from httpx import AsyncClient


class TestConditions:
    """Tests for conditions management."""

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

    async def test_create_condition(self, client: AsyncClient, auth_headers: dict):
        """Test creating a medical condition."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/medical/conditions", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Hypertension",
            "icd10_code": "I10",
            "diagnosed_date": str(date.today()),
            "status": "active",
            "notes": "Essential hypertension",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Hypertension"
        assert data["icd10_code"] == "I10"

    async def test_list_conditions(self, client: AsyncClient, auth_headers: dict):
        """Test listing conditions."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/medical/conditions", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Diabetes Type 2",
            "icd10_code": "E11",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        response = await client.get("/api/v1/medical/conditions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) >= 1

    async def test_get_condition(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific condition."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/medical/conditions", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Asthma",
            "icd10_code": "J45",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        condition_id = create_resp.json()["id"]
        response = await client.get(f"/api/v1/medical/conditions/{condition_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Asthma"

    async def test_update_condition(self, client: AsyncClient, auth_headers: dict):
        """Test updating a condition."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/medical/conditions", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "High Cholesterol",
            "icd10_code": "E78",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        condition_id = create_resp.json()["id"]
        response = await client.patch(f"/api/v1/medical/conditions/{condition_id}", headers=auth_headers, json={
            "status": "resolved",
            "notes": "Managed with diet",
        })
        assert response.status_code == 200
        assert response.json()["status"] == "resolved"

    async def test_delete_condition(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a condition."""
        member_id = await self._create_family_member(client, auth_headers)
        create_resp = await client.post("/api/v1/medical/conditions", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Temporary Condition",
            "icd10_code": "Z00",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        condition_id = create_resp.json()["id"]
        response = await client.delete(f"/api/v1/medical/conditions/{condition_id}", headers=auth_headers)
        assert response.status_code == 204


class TestAllergies:
    """Tests for allergies management."""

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

    async def test_create_allergy(self, client: AsyncClient, auth_headers: dict):
        """Test creating an allergy."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/medical/allergies", headers=auth_headers, json={
            "family_member_id": member_id,
            "allergen": "Penicillin",
            "reaction": "Anaphylaxis",
            "severity": "severe",
            "onset_date": str(date.today()),
        })
        assert response.status_code == 201
        data = response.json()
        assert data["allergen"] == "Penicillin"
        assert data["severity"] == "severe"

    async def test_list_allergies(self, client: AsyncClient, auth_headers: dict):
        """Test listing allergies."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/medical/allergies", headers=auth_headers, json={
            "family_member_id": member_id,
            "allergen": "Peanuts",
            "reaction": "Hives",
            "severity": "moderate",
            "onset_date": str(date.today()),
        })
        response = await client.get("/api/v1/medical/allergies", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestImmunizations:
    """Tests for immunizations management."""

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

    async def test_create_immunization(self, client: AsyncClient, auth_headers: dict):
        """Test creating an immunization record."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/medical/immunizations", headers=auth_headers, json={
            "family_member_id": member_id,
            "vaccine_name": "COVID-19 mRNA",
            "date_administered": str(date.today()),
            "dose_number": 1,
            "lot_number": "ABC123",
            "provider": "Health Clinic",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["vaccine_name"] == "COVID-19 mRNA"
        assert data["dose_number"] == 1

    async def test_list_immunizations(self, client: AsyncClient, auth_headers: dict):
        """Test listing immunizations."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/medical/immunizations", headers=auth_headers, json={
            "family_member_id": member_id,
            "vaccine_name": "Flu Shot",
            "date_administered": str(date.today()),
            "dose_number": 1,
            "lot_number": "XYZ789",
            "provider": "Pharmacy",
        })
        response = await client.get("/api/v1/medical/immunizations", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestProcedures:
    """Tests for procedures management."""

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

    async def test_create_procedure(self, client: AsyncClient, auth_headers: dict):
        """Test creating a procedure record."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.post("/api/v1/medical/procedures", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Appendectomy",
            "date_performed": str(date.today()),
            "provider": "General Hospital",
            "notes": "Laparoscopic",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Appendectomy"

    async def test_list_procedures(self, client: AsyncClient, auth_headers: dict):
        """Test listing procedures."""
        member_id = await self._create_family_member(client, auth_headers)
        await client.post("/api/v1/medical/procedures", headers=auth_headers, json={
            "family_member_id": member_id,
            "name": "Colonoscopy",
            "date_performed": str(date.today()),
            "provider": "GI Clinic",
            "notes": "Screening",
        })
        response = await client.get("/api/v1/medical/procedures", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestMedicalHistory:
    """Tests for medical history summary."""

    async def test_get_medical_history(self, client: AsyncClient, auth_headers: dict):
        """Test getting medical history summary."""
        response = await client.get("/api/v1/medical/history", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "conditions" in data
        assert "allergies" in data
        assert "immunizations" in data
        assert "procedures" in data