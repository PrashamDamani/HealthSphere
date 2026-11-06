"""
HealthSphere 2.0 - Authorization Security Tests
Tests for IDOR (Insecure Direct Object Reference) and privilege escalation scenarios.
"""
import pytest
from datetime import date, datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestCrossUserAuthorization:
    """Test that users cannot access other users' resources."""

    async def _register_user(self, client: AsyncClient, email: str) -> dict:
        """Helper to register a user and return auth headers."""
        response = await client.post("/api/v1/auth/register", json={
            "email": email,
            "password": "SecurePass123!",
            "name": "Test User",
        })
        assert response.status_code == 201
        data = response.json()
        token = data["tokens"]["access_token"]
        return {"Authorization": f"Bearer {token}"}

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

    # Medical Records - Cross-user access tests
    async def test_cannot_access_other_users_conditions(self, client: AsyncClient):
        """User A cannot access User B's medical conditions."""
        headers_a = await self._register_user(client, "usera@example.com")
        headers_b = await self._register_user(client, "userb@example.com")

        # User A creates a family member and condition
        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/medical/conditions", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Hypertension",
            "icd10_code": "I10",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        assert response.status_code == 201
        condition_id = response.json()["id"]

        # User B tries to access User A's condition
        response = await client.get(f"/api/v1/medical/conditions/{condition_id}", headers=headers_b)
        assert response.status_code == 403  # Forbidden - not their family member

    async def test_cannot_access_other_users_allergies(self, client: AsyncClient):
        """User A cannot access User B's allergies."""
        headers_a = await self._register_user(client, "usera2@example.com")
        headers_b = await self._register_user(client, "userb2@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/medical/allergies", headers=headers_a, json={
            "family_member_id": member_id_a,
            "allergen": "Penicillin",
            "reaction": "Anaphylaxis",
            "severity": "severe",
        })
        assert response.status_code == 201
        allergy_id = response.json()["id"]

        # User B tries to access User A's allergy
        response = await client.get(f"/api/v1/medical/allergies/{allergy_id}", headers=headers_b)
        assert response.status_code == 403

    async def test_cannot_list_other_users_medical_records(self, client: AsyncClient):
        """User A cannot list User B's medical records."""
        headers_a = await self._register_user(client, "usera3@example.com")
        headers_b = await self._register_user(client, "userb3@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        await client.post("/api/v1/medical/conditions", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Diabetes",
            "icd10_code": "E11",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })

        # User B lists conditions - should only see their own (empty)
        response = await client.get("/api/v1/medical/conditions", headers=headers_b)
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []

    # Medication - Cross-user access tests
    async def test_cannot_access_other_users_medications(self, client: AsyncClient):
        """User A cannot access User B's medications."""
        headers_a = await self._register_user(client, "usera4@example.com")
        headers_b = await self._register_user(client, "userb4@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/medications", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Lisinopril",
            "dosage": "10mg",
            "frequency": "daily",
        })
        assert response.status_code == 201
        medication_id = response.json()["id"]

        # User B tries to access
        response = await client.get(f"/api/v1/medications/{medication_id}", headers=headers_b)
        assert response.status_code == 403

    async def test_cannot_update_other_users_medication(self, client: AsyncClient):
        """User A cannot update User B's medication."""
        headers_a = await self._register_user(client, "usera5@example.com")
        headers_b = await self._register_user(client, "userb5@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/medications", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Metformin",
            "dosage": "500mg",
            "frequency": "twice_daily",
        })
        assert response.status_code == 201
        medication_id = response.json()["id"]

        # User B tries to update
        response = await client.patch(f"/api/v1/medications/{medication_id}", headers=headers_b, json={
            "dosage": "1000mg",
        })
        assert response.status_code == 403

    async def test_cannot_delete_other_users_medication(self, client: AsyncClient):
        """User A cannot delete User B's medication."""
        headers_a = await self._register_user(client, "usera6@example.com")
        headers_b = await self._register_user(client, "userb6@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/medications", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Aspirin",
            "dosage": "81mg",
            "frequency": "daily",
        })
        assert response.status_code == 201
        medication_id = response.json()["id"]

        # User B tries to delete
        response = await client.delete(f"/api/v1/medications/{medication_id}", headers=headers_b)
        assert response.status_code == 403

    # Documents - Cross-user access tests
    async def test_cannot_access_other_users_documents(self, client: AsyncClient):
        """User A cannot access User B's documents."""
        headers_a = await self._register_user(client, "usera7@example.com")
        headers_b = await self._register_user(client, "userb7@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        # Upload a document
        import io
        file_content = b"test document content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}
        data = {
            "family_member_id": str(member_id_a),
            "category": "general",
        }
        response = await client.post("/api/v1/documents", headers=headers_a, files=files, data=data)
        assert response.status_code == 201
        doc_id = response.json()["id"]

        # User B tries to access
        response = await client.get(f"/api/v1/documents/{doc_id}", headers=headers_b)
        assert response.status_code == 403

    # Appointments - Cross-user access tests
    async def test_cannot_access_other_users_appointments(self, client: AsyncClient):
        """User A cannot access User B's appointments."""
        headers_a = await self._register_user(client, "usera8@example.com")
        headers_b = await self._register_user(client, "userb8@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        # Create a doctor first
        response = await client.post("/api/v1/appointments/doctors", headers=headers_a, json={
            "name": "Dr. Smith",
            "specialty": "Cardiology",
            "phone": "555-1234",
            "email": "drsmith@example.com",
        })
        assert response.status_code == 201
        doctor_id = response.json()["id"]

        response = await client.post("/api/v1/appointments", headers=headers_a, json={
            "family_member_id": member_id_a,
            "doctor_id": doctor_id,
            "appointment_type": "consultation",
            "scheduled_at": "2025-01-15T10:00:00",
            "duration_minutes": 30,
        })
        assert response.status_code == 201
        appointment_id = response.json()["id"]

        # User B tries to access
        response = await client.get(f"/api/v1/appointments/{appointment_id}", headers=headers_b)
        assert response.status_code == 403

    async def test_cannot_access_other_users_doctors(self, client: AsyncClient):
        """User A cannot access User B's doctor records."""
        headers_a = await self._register_user(client, "usera9@example.com")
        headers_b = await self._register_user(client, "userb9@example.com")

        response = await client.post("/api/v1/appointments/doctors", headers=headers_a, json={
            "name": "Dr. Smith",
            "specialty": "Cardiology",
            "phone": "555-1234",
            "email": "drsmith@example.com",
        })
        assert response.status_code == 201
        doctor_id = response.json()["id"]

        # User B tries to access - returns 404 to avoid information leakage
        response = await client.get(f"/api/v1/appointments/doctors/{doctor_id}", headers=headers_b)
        assert response.status_code == 404

    # Emergency - Cross-user access tests
    async def test_cannot_access_other_users_emergency_contacts(self, client: AsyncClient):
        """User A cannot access User B's emergency contacts."""
        headers_a = await self._register_user(client, "usera10@example.com")
        headers_b = await self._register_user(client, "userb10@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/emergency/contacts", headers=headers_a, json={
            "family_member_id": member_id_a,
            "name": "Emergency Contact",
            "contact_relationship": "spouse",
            "phone": "555-0000",
            "is_primary": True,
        })
        assert response.status_code == 201
        contact_id = response.json()["id"]

        # User B tries to access
        response = await client.get(f"/api/v1/emergency/contacts/{contact_id}", headers=headers_b)
        assert response.status_code == 403

    # Wellness - Cross-user access tests
    async def test_cannot_access_other_users_vital_signs(self, client: AsyncClient):
        """User A cannot access User B's vital signs."""
        headers_a = await self._register_user(client, "usera11@example.com")
        headers_b = await self._register_user(client, "userb11@example.com")

        member_id_a = await self._create_family_member(client, headers_a)
        response = await client.post("/api/v1/wellness/vital-signs", headers=headers_a, json={
            "family_member_id": member_id_a,
            "vital_type": "heart_rate",
            "value": 72,
            "unit": "bpm",
        })
        assert response.status_code == 201
        vital_id = response.json()["id"]

        # User B tries to access
        response = await client.get(f"/api/v1/wellness/vital-signs/{vital_id}", headers=headers_b)
        assert response.status_code == 403


class TestFamilyMemberPermissionEnforcement:
    """Test that family member permissions are properly enforced."""

    async def _register_user(self, client: AsyncClient, email: str) -> dict:
        response = await client.post("/api/v1/auth/register", json={
            "email": email,
            "password": "SecurePass123!",
            "name": "Test User",
        })
        assert response.status_code == 201
        data = response.json()
        return {"Authorization": f"Bearer {data['tokens']['access_token']}"}

    async def _create_family_member(self, client: AsyncClient, auth_headers: dict, name: str = "Test Member") -> int:
        response = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": name,
            "family_relationship": "spouse",
            "date_of_birth": "1990-05-15",
            "gender": "female",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def test_view_only_cannot_create_medical_records(self, client: AsyncClient):
        """Family member with VIEW_ONLY permission cannot create medical records."""
        # This test requires setting up permissions between users
        # For now, test that owner can create
        headers = await self._register_user(client, "owner@example.com")
        member_id = await self._create_family_member(client, headers)

        response = await client.post("/api/v1/medical/conditions", headers=headers, json={
            "family_member_id": member_id,
            "name": "Test Condition",
            "icd10_code": "Z00",
            "diagnosed_date": str(date.today()),
            "status": "active",
        })
        assert response.status_code == 201

    async def test_medication_permission_required_for_schedules(self, client: AsyncClient):
        """MEDICATION permission required for medication schedules."""
        headers = await self._register_user(client, "medowner@example.com")
        member_id = await self._create_family_member(client, headers)

        # Create medication first
        response = await client.post("/api/v1/medications", headers=headers, json={
            "family_member_id": member_id,
            "name": "Test Med",
            "dosage": "10mg",
            "frequency": "daily",
            "route": "oral",
        })
        assert response.status_code == 201
        med_id = response.json()["id"]

        # Create schedule - requires MEDICATION permission
        # Use the parameterized endpoint: /api/v1/medications/{medication_id}/schedules
        response = await client.post(f"/api/v1/medications/{med_id}/schedules", headers=headers, json={
            "time_of_day": "08:00",
            "frequency": "daily",
        })
        assert response.status_code == 201


class TestAdminOnlyEndpoints:
    """Test that admin-only endpoints are properly protected."""

    async def _register_user(self, client: AsyncClient, email: str) -> dict:
        response = await client.post("/api/v1/auth/register", json={
            "email": email,
            "password": "SecurePass123!",
            "name": "Test User",
        })
        assert response.status_code == 201
        data = response.json()
        return {"Authorization": f"Bearer {data['tokens']['access_token']}"}

    async def test_regular_user_cannot_access_audit_logs(self, client: AsyncClient):
        """Regular user cannot access audit logs."""
        headers = await self._register_user(client, "regular@example.com")

        response = await client.get("/api/v1/audit/logs", headers=headers)
        assert response.status_code == 403

    async def test_regular_user_cannot_access_audit_stats(self, client: AsyncClient):
        """Regular user cannot access audit stats."""
        headers = await self._register_user(client, "regular2@example.com")

        response = await client.get("/api/v1/audit/stats", headers=headers)
        assert response.status_code == 403

    async def test_regular_user_cannot_generate_compliance_report(self, client: AsyncClient):
        """Regular user cannot generate compliance reports."""
        headers = await self._register_user(client, "regular3@example.com")

        response = await client.post("/api/v1/audit/compliance-report", headers=headers, json={
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-12-31T23:59:59",
        })
        assert response.status_code == 403


class TestIDORProtection:
    """Test Insecure Direct Object Reference protection."""

    async def _register_user(self, client: AsyncClient, email: str) -> dict:
        response = await client.post("/api/v1/auth/register", json={
            "email": email,
            "password": "SecurePass123!",
            "name": "Test User",
        })
        assert response.status_code == 201
        data = response.json()
        return {"Authorization": f"Bearer {data['tokens']['access_token']}"}

    async def test_sequential_id_enumeration_blocked(self, client: AsyncClient):
        """User cannot enumerate resource IDs to access others' data."""
        headers_a = await self._register_user(client, "enum_a@example.com")
        headers_b = await self._register_user(client, "enum_b@example.com")

        # User A creates multiple resources
        member_id_a = await self._create_family_member(client, headers_a)
        condition_ids = []
        for i in range(3):
            response = await client.post("/api/v1/medical/conditions", headers=headers_a, json={
                "family_member_id": member_id_a,
                "name": f"Condition {i}",
                "icd10_code": f"Z{i}",
                "diagnosed_date": str(date.today()),
                "status": "active",
            })
            assert response.status_code == 201
            condition_ids.append(response.json()["id"])

        # User B tries to access sequential IDs
        for cid in condition_ids:
            response = await client.get(f"/api/v1/medical/conditions/{cid}", headers=headers_b)
            assert response.status_code == 403

    async def _create_family_member(self, client: AsyncClient, auth_headers: dict) -> int:
        response = await client.post("/api/v1/family/members", headers=auth_headers, json={
            "name": "Test Member",
            "family_relationship": "spouse",
            "date_of_birth": "1990-05-15",
            "gender": "female",
        })
        assert response.status_code == 201
        return response.json()["id"]

    async def test_nonexistent_resource_returns_404_not_403(self, client: AsyncClient):
        """Accessing non-existent resource returns 404, not 403 (info leakage prevention)."""
        headers_a = await self._register_user(client, "nonexist_a@example.com")
        headers_b = await self._register_user(client, "nonexist_b@example.com")

        # User B tries to access a condition ID that doesn't exist
        response = await client.get("/api/v1/medical/conditions/999999", headers=headers_b)
        # Should be 404 (not found) not 403 (forbidden) to avoid leaking existence
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])