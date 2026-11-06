"""
HealthSphere 2.0 - Audit API Router
Endpoints for audit logging and compliance reporting.
"""
from datetime import datetime, timezone
import json
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from fastapi.responses import Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, and_, func, desc, inspect as sa_inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.family import FamilyMember, FamilyPermission
from app.models.user import User, UserProfile
from app.models.medical import MedicalHistory, Allergy, Immunization, Procedure
from app.models.medication import Medication, MedicationSchedule, MedicationAdherence, Prescription
from app.models.document import Document, LabReport, LabParameter
from app.models.symptom import SymptomAssessment
from app.models.wellness import WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog
from app.models.appointment import Appointment, AppointmentPrescription
from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent, EmergencyAccessLog
from app.models.notification import Notification, NotificationPreference
from app.models.audit import ConsentRecord
from app.schemas.audit import (
    AuditLogResponse,
    AuditLogListResponse,
    AuditLogFilter,
    AuditStatsResponse,
    ComplianceReportRequest,
    ComplianceReportResponse,
    DataExportRequest,
    MessageResponse,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.authorization import (
    AuthorizationService,
    get_auth_service,
)
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["Audit & Compliance"])


# Audit Log Endpoints
@router.get(
    "/logs",
    response_model=AuditLogListResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}},
)
async def list_audit_logs(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    success: Optional[bool] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    ip_address: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> AuditLogListResponse:
    """List audit logs with filtering and pagination (admin only)."""
    if not await auth_service.check_role_access(current_user, ["admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: admin role required",
        )

    query = select(AuditLog)

    if user_id:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
    if resource_id:
        query = query.where(AuditLog.resource_id == resource_id)
    if success is not None:
        query = query.where(AuditLog.success == success)
    if start_date:
        query = query.where(AuditLog.created_at >= start_date)
    if end_date:
        query = query.where(AuditLog.created_at <= end_date)
    if ip_address:
        query = query.where(AuditLog.ip_address == ip_address)

    query = query.order_by(desc(AuditLog.created_at))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return AuditLogListResponse(
        logs=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get(
    "/logs/{log_id}",
    response_model=AuditLogResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_audit_log(
    log_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AuditLogResponse:
    """Get a specific audit log entry (admin only)."""
    if not await auth_service.check_role_access(current_user, ["admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: admin role required",
        )

    result = await db.execute(
        select(AuditLog).where(AuditLog.id == log_id)
    )
    log = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log not found",
        )

    return AuditLogResponse.model_validate(log)


@router.get(
    "/stats",
    response_model=AuditStatsResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}},
)
async def get_audit_stats(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> AuditStatsResponse:
    """Get audit statistics (admin only)."""
    if not await auth_service.check_role_access(current_user, ["admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: admin role required",
        )

    base_query = select(AuditLog)
    if start_date:
        base_query = base_query.where(AuditLog.created_at >= start_date)
    if end_date:
        base_query = base_query.where(AuditLog.created_at <= end_date)

    # Total logs
    total_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total_logs = total_result.scalar() or 0

    # Success rate
    success_result = await db.execute(
        select(func.count()).select_from(
            base_query.where(AuditLog.success == True).subquery()
        )
    )
    success_count = success_result.scalar() or 0
    success_rate = (success_count / total_logs * 100) if total_logs > 0 else 0

    # By action
    action_query = select(
        AuditLog.action,
        func.count(AuditLog.id).label("count")
    ).select_from(base_query.subquery()).group_by(AuditLog.action)
    action_result = await db.execute(action_query)
    by_action = {row.action: row.count for row in action_result.all()}

    # By resource type
    resource_query = select(
        AuditLog.resource_type,
        func.count(AuditLog.id).label("count")
    ).select_from(base_query.subquery()).group_by(AuditLog.resource_type)
    resource_result = await db.execute(resource_query)
    by_resource_type = {row.resource_type: row.count for row in resource_result.all()}

    # By user
    user_query = select(
        AuditLog.user_id,
        func.count(AuditLog.id).label("count")
    ).select_from(base_query.subquery()).group_by(AuditLog.user_id).order_by(desc("count")).limit(10)
    user_result = await db.execute(user_query)
    by_user = {str(row.user_id): row.count for row in user_result.all()}

    # By date (last 30 days)
    from datetime import timedelta
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    date_query = select(
        func.date(AuditLog.created_at).label("date"),
        func.count(AuditLog.id).label("count")
    ).where(AuditLog.created_at >= thirty_days_ago).group_by(func.date(AuditLog.created_at)).order_by(func.date(AuditLog.created_at))
    date_result = await db.execute(date_query)
    by_date = {str(row.date): row.count for row in date_result.all()}

    # Failed actions
    failed_query = select(
        AuditLog.action,
        func.count(AuditLog.id).label("count")
    ).where(
        AuditLog.success == False,
        AuditLog.created_at >= thirty_days_ago,
    ).group_by(AuditLog.action).order_by(desc("count")).limit(10)
    failed_result = await db.execute(failed_query)
    failed_actions = {row.action: row.count for row in failed_result.all()}

    return AuditStatsResponse(
        total_logs=total_logs,
        success_rate=round(success_rate, 2),
        by_action=by_action,
        by_resource_type=by_resource_type,
        by_user=by_user,
        by_date=by_date,
        failed_actions=failed_actions,
    )


# User's own audit logs
@router.get(
    "/my-logs",
    response_model=AuditLogListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_my_audit_logs(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> AuditLogListResponse:
    """List current user's audit logs."""
    query = select(AuditLog).where(AuditLog.user_id == current_user.id)

    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
    if start_date:
        query = query.where(AuditLog.created_at >= start_date)
    if end_date:
        query = query.where(AuditLog.created_at <= end_date)

    query = query.order_by(desc(AuditLog.created_at))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return AuditLogListResponse(
        logs=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


# Compliance Report
@router.post(
    "/compliance-report",
    response_model=ComplianceReportResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def generate_compliance_report(
    request: Request,
    data: ComplianceReportRequest,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ComplianceReportResponse:
    """Generate DPDP compliance report (admin only)."""
    if not await auth_service.check_role_access(current_user, ["admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: admin role required",
        )

    ip, user_agent = await get_client_info(request)

    # Build query for audit logs in date range
    query = select(AuditLog).where(
        AuditLog.created_at >= data.start_date,
        AuditLog.created_at <= data.end_date,
    )

    if data.user_ids:
        query = query.where(AuditLog.user_id.in_(data.user_ids))
    if data.actions:
        query = query.where(AuditLog.action.in_(data.actions))
    if data.resource_types:
        query = query.where(AuditLog.resource_type.in_(data.resource_types))

    result = await db.execute(query)
    logs = result.scalars().all()

    # Generate report data
    report_data = {
        "total_events": len(logs),
        "by_user": {},
        "by_action": {},
        "by_resource_type": {},
        "failed_events": [],
        "data_access_events": [],
        "data_modification_events": [],
    }

    for log in logs:
        # By user
        user_key = str(log.user_id)
        report_data["by_user"][user_key] = report_data["by_user"].get(user_key, 0) + 1

        # By action
        report_data["by_action"][log.action] = report_data["by_action"].get(log.action, 0) + 1

        # By resource type
        report_data["by_resource_type"][log.resource_type] = report_data["by_resource_type"].get(log.resource_type, 0) + 1

        # Failed events
        if not log.success:
            report_data["failed_events"].append({
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "error_message": log.error_message,
                "created_at": log.created_at.isoformat(),
            })

        # Data access events
        if log.action in ["view", "read", "export", "download"]:
            report_data["data_access_events"].append({
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at.isoformat(),
            })

        # Data modification events
        if log.action in ["create", "update", "delete", "modify"]:
            report_data["data_modification_events"].append({
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            })

    # Generate summary
    summary = {
        "report_period": f"{data.start_date.date()} to {data.end_date.date()}",
        "generated_at": datetime.utcnow().isoformat(),
        "generated_by": current_user.id,
        "total_users_involved": len(report_data["by_user"]),
        "total_actions": len(report_data["by_action"]),
        "total_resource_types": len(report_data["by_resource_type"]),
        "failed_events_count": len(report_data["failed_events"]),
        "data_access_events_count": len(report_data["data_access_events"]),
        "data_modification_events_count": len(report_data["data_modification_events"]),
        "scope_note": "This is an audit-activity summary, not a legal compliance assessment or certification. "
                      "Event coverage depends on the application paths that currently emit audit records.",
    }

    audit_logger.log(
        user_id=current_user.id,
        action="generate_compliance_report",
        resource_type="compliance_report",
        resource_id=None,
        ip_address=ip,
        user_agent=user_agent,
        details={
            "start_date": data.start_date.isoformat(),
            "end_date": data.end_date.isoformat(),
            "total_events": len(logs),
        },
        success=True,
    )

    logger.info("Compliance report generated", user_id=current_user.id, event_count=len(logs), ip=ip)

    return ComplianceReportResponse(
        report_id=f"compliance_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
        generated_at=datetime.utcnow(),
        summary=summary,
        data=report_data,
    )


# Data Export: synchronous JSON export of the authenticated user's own records.
@router.post(
    "/data-export",
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Unsupported export format"}},
)
async def request_data_export(
    request: Request,
    data: DataExportRequest,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Download a structured JSON copy of the authenticated user's records."""
    if data.format.lower() != "json":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only JSON export is supported in this version.",
        )
    if data.user_id is not None and data.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can export only your own data.",
        )

    member_result = await db.execute(
        select(FamilyMember.id).where(FamilyMember.user_id == current_user.id)
    )
    member_ids = list(member_result.scalars().all())
    payload: dict[str, object] = {
        "product": "HealthSphere",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": {},
        "records": {},
        "notes": [
            "This export contains records currently stored in this HealthSphere account.",
            "Uploaded document file contents are not embedded; download each document separately from the Documents area.",
            "Authentication secrets, password hashes and session tokens are excluded.",
        ],
    }

    # Include only the user's own account data and records linked to their family profiles.
    account_result = await db.execute(select(User).where(User.id == current_user.id))
    account = account_result.scalar_one_or_none()
    if account:
        payload["account"] = {
            "id": account.id,
            "email": account.email,
            "name": account.name,
            "phone": account.phone,
            "role": account.role,
            "is_verified": account.is_verified,
            "created_at": account.created_at,
        }

    models = [
        UserProfile, FamilyMember, FamilyPermission, MedicalHistory, Allergy,
        Immunization, Procedure, Medication, MedicationSchedule, MedicationAdherence,
        Prescription, Document, LabReport, LabParameter, SymptomAssessment,
        WellnessLog, Vaccination, PreventiveScreening, VitalSignsLog, Appointment,
        AppointmentPrescription, EmergencyContact, EmergencyMedicalId, EmergencyEvent,
        EmergencyAccessLog, Notification, NotificationPreference, ConsentRecord, AuditLog,
    ]

    medication_id_result = await db.execute(
        select(Medication.id).where(Medication.user_id == current_user.id)
    )
    medication_ids = list(medication_id_result.scalars().all())
    appointment_id_result = await db.execute(
        select(Appointment.id).where(Appointment.user_id == current_user.id)
    )
    appointment_ids = list(appointment_id_result.scalars().all())
    lab_report_id_result = await db.execute(
        select(LabReport.id).where(LabReport.family_member_id.in_(member_ids))
    ) if member_ids else None
    lab_report_ids = list(lab_report_id_result.scalars().all()) if lab_report_id_result else []

    sensitive_columns = {
        "password_hash", "token", "token_hash", "refresh_token_hash", "access_token",
        "secret", "secret_key", "storage_path", "thumbnail_path", "file_path",
    }
    for model in models:
        column_names = {column.key for column in sa_inspect(model).mapper.column_attrs}
        filters = []
        if "user_id" in column_names:
            filters.append(model.user_id == current_user.id)
        if "uploaded_by_user_id" in column_names:
            filters.append(model.uploaded_by_user_id == current_user.id)
        if "family_member_id" in column_names:
            filters.append(model.family_member_id.in_(member_ids) if member_ids else model.family_member_id == -1)
        if model is FamilyPermission:
            filters.append(model.granted_to_user_id == current_user.id)
        if model is MedicationSchedule:
            filters.append(model.medication_id.in_(medication_ids) if medication_ids else model.medication_id == -1)
        if model is AppointmentPrescription:
            filters.append(model.appointment_id.in_(appointment_ids) if appointment_ids else model.appointment_id == -1)
        if model is LabParameter:
            filters.append(model.lab_report_id.in_(lab_report_ids) if lab_report_ids else model.lab_report_id == -1)

        if not filters:
            continue
        # For tables with multiple ownership columns, all filters must match.
        query = select(model).where(*filters)
        rows = (await db.execute(query)).scalars().all()
        records = []
        for row in rows:
            item = {}
            for column in sa_inspect(row).mapper.column_attrs:
                key = column.key
                if key.lower() in sensitive_columns or key.lower().endswith(("_token", "_token_hash", "_secret")):
                    continue
                item[key] = getattr(row, key)
            records.append(jsonable_encoder(item))
        payload["records"][model.__tablename__] = records

    ip, user_agent = await get_client_info(request)
    audit_logger.log(
        user_id=current_user.id,
        action="download_data_export",
        resource_type="data_export",
        resource_id=None,
        ip_address=ip,
        user_agent=user_agent,
        details={"format": "json"},
        success=True,
    )

    body = json.dumps(jsonable_encoder(payload), ensure_ascii=False, indent=2).encode("utf-8")
    filename = f"healthsphere-data-{datetime.now(timezone.utc).strftime('%Y%m%d')}.json"
    return Response(
        content=body,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


# Audit log export for admins
@router.post(
    "/logs/export",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}},
)
async def export_audit_logs(
    request: Request,
    data: AuditLogFilter,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Export audit logs (admin only)."""
    if not await auth_service.check_role_access(current_user, ["admin"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: admin role required",
        )

    ip, user_agent = await get_client_info(request)

    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Server-side audit-log file export is not available. Use the filtered audit log view.",
    )

    audit_logger.log(
        user_id=current_user.id,
        action="export_audit_logs",
        resource_type="audit_log_export",
        resource_id=export_id,
        ip_address=ip,
        user_agent=user_agent,
        details=data.model_dump(exclude_none=True),
        success=True,
    )

    logger.info("Audit log export requested", user_id=current_user.id, export_id=export_id, ip=ip)

    return MessageResponse(
        message=f"Audit log export queued (ID: {export_id}). You will be notified when ready."
    )