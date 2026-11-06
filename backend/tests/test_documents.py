"""Tests for Documents API endpoints."""
import pytest
from datetime import date
from httpx import AsyncClient
import io


class TestDocuments:
    """Tests for document management."""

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

    async def test_upload_document(self, client: AsyncClient, auth_headers: dict):
        """Test uploading a document."""
        member_id = await self._create_family_member(client, auth_headers)
        # Create a simple test file
        file_content = b"Test document content"
        files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
        data = {"family_member_id": str(member_id), "category": "lab_report", "description": "Test lab report"}

        response = await client.post("/api/v1/documents", headers=auth_headers, files=files, data=data)
        assert response.status_code == 201
        result = response.json()
        assert result["original_filename"] == "test.txt"
        assert result["category"] == "lab_report"

    async def test_list_documents(self, client: AsyncClient, auth_headers: dict):
        """Test listing documents."""
        member_id = await self._create_family_member(client, auth_headers)
        file_content = b"Test content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}
        data = {"family_member_id": str(member_id), "category": "medical_record"}
        await client.post("/api/v1/documents", headers=auth_headers, files=files, data=data)

        response = await client.get("/api/v1/documents", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    async def test_get_document(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific document."""
        member_id = await self._create_family_member(client, auth_headers)
        file_content = b"Test content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}
        data = {"family_member_id": str(member_id), "category": "medical_record"}
        upload_resp = await client.post("/api/v1/documents", headers=auth_headers, files=files, data=data)
        doc_id = upload_resp.json()["id"]

        response = await client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == doc_id

    async def test_delete_document(self, client: AsyncClient, auth_headers: dict):
        """Test deleting a document."""
        member_id = await self._create_family_member(client, auth_headers)
        file_content = b"Temp document"
        files = {"file": ("temp.txt", io.BytesIO(file_content), "text/plain")}
        data = {"family_member_id": str(member_id)}
        upload_resp = await client.post("/api/v1/documents", headers=auth_headers, files=files, data=data)
        doc_id = upload_resp.json()["id"]

        response = await client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)
        assert response.status_code == 204


class TestLabReports:
    """Tests for lab reports."""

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

    async def test_create_lab_report(self, client: AsyncClient, auth_headers: dict):
        """Test creating a lab report."""
        member_id = await self._create_family_member(client, auth_headers)
        # First upload a document
        file_content = b"Test lab document"
        files = {"file": ("lab.pdf", io.BytesIO(file_content), "application/pdf")}
        data = {"family_member_id": str(member_id), "category": "lab_report"}
        upload_resp = await client.post("/api/v1/documents", headers=auth_headers, files=files, data=data)
        doc_id = upload_resp.json()["id"]

        response = await client.post("/api/v1/documents/lab-reports", headers=auth_headers, json={
            "document_id": doc_id,
            "lab_name": "Quest Diagnostics",
            "test_date": str(date.today()),
            "parameters": [
                {"name": "Glucose", "value": "95", "unit": "mg/dL", "reference_range": "70-100", "flag": "normal"},
                {"name": "Cholesterol", "value": "220", "unit": "mg/dL", "reference_range": "<200", "flag": "high"},
            ],
        })
        assert response.status_code == 201
        data = response.json()
        assert data["lab_name"] == "Quest Diagnostics"

    async def test_list_lab_reports(self, client: AsyncClient, auth_headers: dict):
        """Test listing lab reports."""
        member_id = await self._create_family_member(client, auth_headers)
        response = await client.get("/api/v1/documents/lab-reports", headers=auth_headers)
        assert response.status_code == 200
        assert "items" in response.json()


class TestDocumentCategories:
    """Tests for document categories."""

    async def test_get_categories(self, client: AsyncClient, auth_headers: dict):
        """Test getting document categories."""
        response = await client.get("/api/v1/documents/categories", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "categories" in data