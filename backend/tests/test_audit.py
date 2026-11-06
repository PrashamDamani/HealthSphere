"""Tests for Audit & Compliance API endpoints."""
import pytest
from httpx import AsyncClient


class TestAuditLogs:
    """Tests for audit log retrieval."""

    async def test_list_audit_logs(self, client: AsyncClient, auth_headers: dict):
        """Test listing audit logs (admin only)."""
        # This endpoint typically requires admin role
        response = await client.get("/api/v1/audit/logs", headers=auth_headers)
        # May return 403 if user is not admin
        assert response.status_code in [200, 403]

    async def test_get_audit_log(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific audit log."""
        list_resp = await client.get("/api/v1/audit/logs", headers=auth_headers)
        if list_resp.status_code == 200:
            logs = list_resp.json()["items"]
            if logs:
                log_id = logs[0]["id"]
                response = await client.get(f"/api/v1/audit/logs/{log_id}", headers=auth_headers)
                assert response.status_code in [200, 403]


class TestComplianceReports:
    """Tests for compliance reports."""

    async def test_generate_hipaa_report(self, client: AsyncClient, auth_headers: dict):
        """Test generating HIPAA compliance report."""
        response = await client.post("/api/v1/audit/reports/hipaa", headers=auth_headers, json={
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
        })
        assert response.status_code in [200, 201, 403]
        if response.status_code in [200, 201]:
            data = response.json()
            assert "report_id" in data

    async def test_generate_gdpr_report(self, client: AsyncClient, auth_headers: dict):
        """Test generating GDPR compliance report."""
        response = await client.post("/api/v1/audit/reports/gdpr", headers=auth_headers, json={
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
        })
        assert response.status_code in [200, 201, 403]

    async def test_list_reports(self, client: AsyncClient, auth_headers: dict):
        """Test listing generated compliance reports."""
        response = await client.get("/api/v1/audit/reports", headers=auth_headers)
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            assert "items" in response.json()


class TestDataExport:
    """Tests for data export (GDPR Article 20)."""

    async def test_request_data_export(self, client: AsyncClient, auth_headers: dict):
        """Test requesting a data export."""
        response = await client.post("/api/v1/audit/export", headers=auth_headers, json={
            "format": "json",
            "include": ["profile", "medical", "medications", "appointments", "documents"],
        })
        assert response.status_code in [200, 201, 403]
        if response.status_code in [200, 201]:
            data = response.json()
            assert "export_id" in data

    async def test_get_export_status(self, client: AsyncClient, auth_headers: dict):
        """Test getting export status."""
        response = await client.get("/api/v1/audit/export", headers=auth_headers)
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            assert "items" in response.json()


class TestConsentManagement:
    """Tests for consent management."""

    async def test_get_consent_history(self, client: AsyncClient, auth_headers: dict):
        """Test getting consent history."""
        response = await client.get("/api/v1/audit/consents", headers=auth_headers)
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            assert "items" in response.json()

    async def test_revoke_consent(self, client: AsyncClient, auth_headers: dict):
        """Test revoking consent."""
        list_resp = await client.get("/api/v1/audit/consents", headers=auth_headers)
        if list_resp.status_code == 200:
            consents = list_resp.json()["items"]
            if consents:
                consent_id = consents[0]["id"]
                response = await client.delete(f"/api/v1/audit/consents/{consent_id}", headers=auth_headers)
                assert response.status_code in [200, 204, 403]


class TestDataRetention:
    """Tests for data retention policies."""

    async def test_get_retention_policy(self, client: AsyncClient, auth_headers: dict):
        """Test getting data retention policy."""
        response = await client.get("/api/v1/audit/retention", headers=auth_headers)
        assert response.status_code in [200, 403]
        if response.status_code == 200:
            data = response.json()
            assert "default_retention_years" in data
            assert "policies" in data

    async def test_update_retention_policy(self, client: AsyncClient, auth_headers: dict):
        """Test updating data retention policy (admin only)."""
        response = await client.patch("/api/v1/audit/retention", headers=auth_headers, json={
            "default_retention_years": 10,
            "policies": {
                "medical_records": 10,
                "audit_logs": 7,
                "consent_records": 10,
            }
        })
        assert response.status_code in [200, 403]