"""
HealthSphere 2.0 - Document API Router
Endpoints for document and lab report management.
"""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status, UploadFile, File, Form
from fastapi.responses import Response
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import get_settings
from app.models.document import Document, LabReport, LabParameter
from app.models import DocumentCategory
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    LabReportCreate,
    LabReportUpdate,
    LabReportResponse,
    LabParameterCreate,
    LabParameterResponse,
    DocumentUploadResponse,
    OCRProcessRequest,
    OCRProcessResponse,
    MessageResponse,
    DocumentCategoriesResponse,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.authorization import (
    AuthorizationService,
    get_auth_service,
    PermissionGroups,
)
from app.core.logging import get_logger, get_audit_logger
from app.services.file_storage import FileStorageError, validate_upload, save_document, read_document
from app.services.ocr_service import ocr_service

logger = get_logger(__name__)
audit_logger = get_audit_logger()
settings = get_settings()
router = APIRouter(tags=["Documents"], redirect_slashes=True)


# Document Categories Endpoint (must be before /{document_id})
@router.get(
    "/categories",
    response_model=DocumentCategoriesResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_document_categories(
    current_user = Depends(get_current_user),
) -> DocumentCategoriesResponse:
    """Get available document categories."""
    categories = [category.value for category in DocumentCategory]
    return DocumentCategoriesResponse(categories=categories)


# Lab Report Endpoints (must be before /{document_id})
@router.post(
    "/lab-reports",
    response_model=LabReportResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Document not found"}, 409: {"description": "A report is already linked to this document"}, 422: {"description": "Validation error"}},
)
async def create_lab_report(
    request: Request,
    data: LabReportCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> LabReportResponse:
    """Attach an uploaded health-vault document to a structured lab report."""
    ip, user_agent = await get_client_info(request)

    document_result = await db.execute(
        select(Document).where(
            Document.id == data.document_id,
            Document.uploaded_by_user_id == current_user.id,
            Document.is_deleted == False,
        )
    )
    document = document_result.scalar_one_or_none()
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded document not found")
    if document.family_member_id != data.family_member_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The selected document does not belong to the selected family profile")

    member = await auth_service.check_family_member_access(
        data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to create a lab report for this family member")

    existing_result = await db.execute(select(LabReport.id).where(LabReport.document_id == document.id))
    if existing_result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A lab report is already linked to this document")

    report_data = data.model_dump()
    lab_report = LabReport(**report_data)
    db.add(lab_report)
    await db.commit()
    refreshed_result = await db.execute(
        select(LabReport).options(selectinload(LabReport.parameters)).where(LabReport.id == lab_report.id)
    )
    lab_report = refreshed_result.scalar_one()

    audit_logger.log(
        user_id=current_user.id,
        action="create_lab_report",
        resource_type="lab_report",
        resource_id=lab_report.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "document_id": data.document_id},
        success=True,
    )

    logger.info("Lab report created", user_id=current_user.id, lab_report_id=lab_report.id, ip=ip)
    return LabReportResponse.model_validate(lab_report)


@router.get(
    "/lab-reports",
    response_model=List[LabReportResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_lab_reports(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    include_deleted: bool = False,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[LabReportResponse]:
    """List lab reports."""
    if family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            result = await auth_service.db.execute(
                select(FamilyMember).where(FamilyMember.id == family_member_id)
            )
            exists = result.scalar_one_or_none()
            if not exists:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Family member not found",
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's lab reports",
            )

    # LabReport doesn't have user_id, ownership is through Document.uploaded_by_user_id
    # Join with Document to filter by user
    query = select(LabReport).options(selectinload(LabReport.parameters)).join(Document, LabReport.document_id == Document.id).where(
        Document.uploaded_by_user_id == current_user.id
    )

    if family_member_id:
        query = query.where(LabReport.family_member_id == family_member_id)

    if status_filter:
        query = query.where(LabReport.status == status_filter)

    if not include_deleted:
        query = query.where(LabReport.is_deleted == False)

    query = query.order_by(LabReport.created_at.desc())
    result = await db.execute(query)
    lab_reports = result.scalars().all()
    return [LabReportResponse.model_validate(lr) for lr in lab_reports]


@router.get(
    "/lab-reports/{lab_report_id}",
    response_model=LabReportResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_lab_report(
    lab_report_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> LabReportResponse:
    """Get a specific lab report with parameters."""
    result = await db.execute(
        select(LabReport)
        .options(selectinload(LabReport.parameters))
        .join(Document, LabReport.document_id == Document.id)
        .where(LabReport.id == lab_report_id, Document.uploaded_by_user_id == current_user.id)
    )
    lab_report = result.scalar_one_or_none()

    if not lab_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lab report not found",
        )

    member = await auth_service.check_family_member_access(
        lab_report.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this lab report",
        )

    return LabReportResponse.model_validate(lab_report)


@router.post(
    "/lab-reports/{lab_report_id}/parameters",
    response_model=LabParameterResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Lab report not found"}, 422: {"description": "Validation error"}},
)
async def create_lab_parameter(
    request: Request,
    lab_report_id: int,
    data: LabParameterCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> LabParameterResponse:
    """Add a lab parameter to a lab report."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(LabReport).where(LabReport.id == lab_report_id)
    )
    lab_report = result.scalar_one_or_none()

    if not lab_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lab report not found",
        )

    member = await auth_service.check_family_member_access(
        lab_report.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to add parameters to this lab report",
        )

    if data.lab_report_id != lab_report_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lab report ID mismatch",
        )

    parameter = LabParameter(**data.model_dump())
    db.add(parameter)
    await db.commit()
    await db.refresh(parameter)

    audit_logger.log(
        user_id=current_user.id,
        action="create_lab_parameter",
        resource_type="lab_parameter",
        resource_id=parameter.id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Lab parameter created", user_id=current_user.id, parameter_id=parameter.id, ip=ip)
    return LabParameterResponse.model_validate(parameter)


# Document Endpoints
@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 413: {"description": "File too large"}, 422: {"description": "Validation error"}},
)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    family_member_id: int = Form(...),
    category: str = Form("general"),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    document_date: Optional[datetime] = Form(None),
    provider_name: Optional[str] = Form(None),
    provider_type: Optional[str] = Form(None),
    is_confidential: bool = Form(False),
    tags: Optional[str] = Form(None),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DocumentResponse:
    """Upload a document file and create document record."""
    ip, user_agent = await get_client_info(request)

    member = await auth_service.check_family_member_access(
        family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to upload documents for this family member",
        )

    file_content = await file.read()
    file_size = len(file_content)
    max_size = settings.STORAGE_MAX_FILE_SIZE_MB * 1024 * 1024
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the configured limit ({settings.STORAGE_MAX_FILE_SIZE_MB} MB)",
        )

    try:
        # Validate metadata before persisting the uploaded bytes so an invalid category
        # cannot leave an orphaned encrypted file on disk.
        selected_category = DocumentCategory(category)
        safe_filename, detected_mime_type = validate_upload(
            file.filename, file.content_type, file_content
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    try:
        storage_key = save_document(current_user.id, family_member_id, safe_filename, file_content)
    except FileStorageError as exc:
        logger.error("Document storage failed", user_id=current_user.id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage is temporarily unavailable",
        ) from exc

    document = Document(
        uploaded_by_user_id=current_user.id,
        family_member_id=family_member_id,
        category=selected_category,
        filename=(title or Path(safe_filename).stem)[:255],
        original_filename=safe_filename,
        mime_type=detected_mime_type,
        size_bytes=len(file_content),
        storage_path=storage_key,
        description=description,
        document_date=document_date,
        provider_name=provider_name,
        provider_type=provider_type,
        is_confidential=is_confidential,
        checksum=hashlib.sha256(file_content).hexdigest(),
        tags=[tag.strip() for tag in (tags or "").split(",") if tag.strip()],
        ocr_status="pending",
    )
    try:
        db.add(document)
        await db.commit()
        await db.refresh(document)
    except Exception:
        await db.rollback()
        # Do not leave orphaned patient documents behind after a DB failure.
        from app.services.file_storage import delete_document
        delete_document(storage_key)
        raise

    audit_logger.log(
        user_id=current_user.id,
        action="upload_document",
        resource_type="document",
        resource_id=document.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": family_member_id, "file_name": file.filename, "size": file_size},
        success=True,
    )

    logger.info("Document uploaded", user_id=current_user.id, document_id=document.id, ip=ip)
    return DocumentResponse.model_validate(document)


@router.get(
    "",
    response_model=List[DocumentResponse],
    responses={401: {"description": "Unauthorized"}},
)
async def list_documents(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = None,
    include_deleted: bool = False,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> List[DocumentResponse]:
    """List documents."""
    if family_member_id:
        member = await auth_service.check_family_member_access(
            family_member_id, current_user, PermissionGroups.VIEW_ONLY
        )
        if not member:
            result = await auth_service.db.execute(
                select(FamilyMember).where(FamilyMember.id == family_member_id)
            )
            exists = result.scalar_one_or_none()
            if not exists:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Family member not found",
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's documents",
            )

    query = select(Document).where(Document.uploaded_by_user_id == current_user.id)

    if family_member_id:
        query = query.where(Document.family_member_id == family_member_id)

    if category:
        query = query.where(Document.category == category)

    if status_filter:
        status_map = {
            "uploaded": "pending",
            "processing": "processing",
            "processed": "completed",
            "failed": "failed",
        }
        stored_status = status_map.get(status_filter)
        if stored_status is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Unsupported document status filter",
            )
        query = query.where(Document.ocr_status == stored_status)

    if not include_deleted:
        query = query.where(Document.is_deleted == False)

    query = query.order_by(Document.created_at.desc())
    result = await db.execute(query)
    documents = result.scalars().all()
    return [DocumentResponse.model_validate(d) for d in documents]


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_document(
    document_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DocumentResponse:
    """Get a specific document."""
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    member = await auth_service.check_family_member_access(
        document.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this document",
        )

    return DocumentResponse.model_validate(document)


@router.get(
    "/{document_id}/download",
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def download_document(
    document_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> Response:
    """Download a document after checking family-member access."""
    result = await db.execute(select(Document).where(
        Document.id == document_id, Document.is_deleted == False
    ))
    document = result.scalar_one_or_none()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    member = await auth_service.check_family_member_access(
        document.family_member_id, current_user, PermissionGroups.VIEW_ONLY
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this document")
    try:
        content = read_document(document.storage_path)
    except FileStorageError as exc:
        logger.error("Document download failed", document_id=document.id, error=str(exc))
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document file is unavailable") from exc
    safe_filename = re.sub(r"[^A-Za-z0-9._-]", "_", document.original_filename or "document")[:180]
    return Response(
        content=content,
        media_type=document.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.put(
    "/{document_id}",
    response_model=DocumentResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_document(
    request: Request,
    document_id: int,
    data: DocumentUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> DocumentResponse:
    """Update a document."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    member = await auth_service.check_family_member_access(
        document.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update this document",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(document, field, value)

    document.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(document)

    audit_logger.log(
        user_id=current_user.id,
        action="update_document",
        resource_type="document",
        resource_id=document_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Document updated", user_id=current_user.id, document_id=document_id, ip=ip)
    return DocumentResponse.model_validate(document)


@router.delete(
    "/{document_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_document(
    request: Request,
    document_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete a document (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    member = await auth_service.check_family_member_access(
        document.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete this document",
        )

    document.is_deleted = True
    document.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_document",
        resource_type="document",
        resource_id=document_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Document deleted", user_id=current_user.id, document_id=document_id, ip=ip)
    return MessageResponse(message="Document deleted successfully")


@router.post(
    "/{document_id}/ocr",
    response_model=OCRProcessResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def process_document_ocr(
    request: Request,
    document_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> OCRProcessResponse:
    """Trigger OCR processing for a document."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    member = await auth_service.check_family_member_access(
        document.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to process this document",
        )

    if not ocr_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OCR is not available on this server. Install and configure Tesseract, then enable OCR_ENABLED.",
        )

    try:
        content = read_document(document.storage_path)
        suffix = Path(document.original_filename or "document.pdf").suffix.lower()
        with NamedTemporaryFile(suffix=suffix) as temp_file:
            temp_file.write(content)
            temp_file.flush()
            result = await ocr_service.process_file(temp_file.name)

        processing_error = result.extracted_data.get("error") if result.extracted_data else None
        document.ocr_text = result.text
        document.ocr_confidence = result.confidence
        document.extracted_data = result.extracted_data or {}
        document.ocr_processed_at = datetime.now(timezone.utc)
        document.ocr_status = "failed" if processing_error else "completed"
        await db.commit()
        await db.refresh(document)
    except FileStorageError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document file is unavailable") from exc
    except Exception as exc:
        await db.rollback()
        logger.exception("Document OCR processing failed", document_id=document_id)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OCR processing failed") from exc

    audit_logger.log(
        user_id=current_user.id,
        action="process_document_ocr",
        resource_type="document",
        resource_id=document_id,
        ip_address=ip,
        user_agent=user_agent,
        success=document.ocr_status == "completed",
    )

    logger.info("OCR processed", user_id=current_user.id, document_id=document_id, status=document.ocr_status, ip=ip)
    return OCRProcessResponse(
        document_id=document_id,
        status=document.status,
        extracted_text=document.ocr_text,
        confidence=document.ocr_confidence,
        extracted_data=document.extracted_data,
    )