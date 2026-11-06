"""
HealthSphere 2.0 - Medical API Router
Endpoints for medical history, allergies, immunizations, and procedures management.
"""
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.medical import MedicalHistory, Allergy, Immunization, Procedure
from app.models.family import FamilyMember, FamilyPermission
from app.schemas.medical import (
    ConditionCreate,
    ConditionUpdate,
    ConditionResponse,
    ConditionListResponse,
    MedicalHistoryCreate,
    MedicalHistoryUpdate,
    MedicalHistoryResponse,
    AllergyCreate,
    AllergyUpdate,
    AllergyResponse,
    AllergyListResponse,
    ImmunizationCreate,
    ImmunizationUpdate,
    ImmunizationResponse,
    ImmunizationListResponse,
    ProcedureCreate,
    ProcedureUpdate,
    ProcedureResponse,
    ProcedureListResponse,
    MedicalHistorySummaryResponse,
    MessageResponse,
)
from app.api.v1.auth import get_current_user, get_client_info
from app.core.authorization import (
    require_family_member_view,
    require_family_member_health_records,
    require_family_member_medication,
    require_family_member_caretaker,
    AuthorizationService,
    get_auth_service,
    PermissionGroups,
)
from app.core.logging import get_logger, get_audit_logger

logger = get_logger(__name__)
audit_logger = get_audit_logger()
router = APIRouter(tags=["Medical Records"], redirect_slashes=False)


# Condition Endpoints (test-compatible)
@router.post(
    "/conditions",
    response_model=ConditionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_condition(
    request: Request,
    data: ConditionCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ConditionResponse:
    """Create a new condition record."""
    ip, user_agent = await get_client_info(request)

    # Check authorization for family member access
    member = await auth_service.check_family_member_access(data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == data.family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this family member's data",
        )

    condition = MedicalHistory(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        condition=data.name,
        icd10_code=data.icd10_code,
        diagnosed_date=data.diagnosed_date,
        status=data.status,
        notes=data.notes,
    )
    db.add(condition)
    await db.commit()
    await db.refresh(condition)

    audit_logger.log(
        user_id=current_user.id,
        action="create_condition",
        resource_type="medical_history",
        resource_id=condition.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "condition": data.name},
        success=True,
    )

    logger.info("Condition created", user_id=current_user.id, condition_id=condition.id, ip=ip)
    return ConditionResponse.model_validate(condition)


@router.get(
    "/conditions",
    response_model=ConditionListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_conditions(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ConditionListResponse:
    """List condition records."""
    # If family_member_id provided, check authorization
    if family_member_id:
        member = await auth_service.check_family_member_access(family_member_id, current_user, PermissionGroups.VIEW_ONLY)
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
                detail="Access denied to this family member's data",
            )

    query = select(MedicalHistory).where(MedicalHistory.user_id == current_user.id)

    if family_member_id:
        query = query.where(MedicalHistory.family_member_id == family_member_id)

    query = query.where(MedicalHistory.is_deleted == False)
    query = query.order_by(MedicalHistory.created_at.desc())

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Paginate
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    conditions = result.scalars().all()

    return ConditionListResponse(
        items=[ConditionResponse.model_validate(c) for c in conditions],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get(
    "/conditions/{condition_id}",
    response_model=ConditionResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_condition(
    condition_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ConditionResponse:
    """Get a specific condition record."""
    result = await db.execute(
        select(MedicalHistory).where(MedicalHistory.id == condition_id)
    )
    condition = result.scalar_one_or_none()

    if not condition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Condition record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(condition.family_member_id, current_user, PermissionGroups.VIEW_ONLY)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this condition record",
        )

    return ConditionResponse.model_validate(condition)


@router.patch(
    "/conditions/{condition_id}",
    response_model=ConditionResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_condition(
    request: Request,
    condition_id: int,
    data: ConditionUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ConditionResponse:
    """Update a condition record."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(MedicalHistory).where(MedicalHistory.id == condition_id)
    )
    condition = result.scalar_one_or_none()

    if not condition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Condition record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(condition.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this condition record",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "name" in update_data:
        update_data["condition"] = update_data.pop("name")
    if "diagnosed_date" in update_data:
        update_data["diagnosed_date"] = update_data["diagnosed_date"]
    if "status" in update_data:
        update_data["status"] = update_data["status"]

    for field, value in update_data.items():
        setattr(condition, field, value)

    condition.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(condition)

    audit_logger.log(
        user_id=current_user.id,
        action="update_condition",
        resource_type="medical_history",
        resource_id=condition_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Condition updated", user_id=current_user.id, condition_id=condition_id, ip=ip)
    return ConditionResponse.model_validate(condition)


@router.delete(
    "/conditions/{condition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_condition(
    request: Request,
    condition_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> None:
    """Delete a condition record (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(MedicalHistory).where(MedicalHistory.id == condition_id)
    )
    condition = result.scalar_one_or_none()

    if not condition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Condition record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(condition.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this condition record",
        )

    condition.is_deleted = True
    condition.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_condition",
        resource_type="medical_history",
        resource_id=condition_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Condition deleted", user_id=current_user.id, condition_id=condition_id, ip=ip)


# Allergy Endpoints (test-compatible)
@router.post(
    "/allergies",
    response_model=AllergyResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_allergy(
    request: Request,
    data: AllergyCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AllergyResponse:
    """Create a new allergy record."""
    ip, user_agent = await get_client_info(request)

    # Check authorization for family member access
    member = await auth_service.check_family_member_access(data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == data.family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this family member's data",
        )

    allergy = Allergy(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        allergen=data.allergen,
        allergen_category=data.allergy_type,
        severity=data.severity,
        reaction=data.reaction,
        onset_date=data.onset_date,
        diagnosed_by=data.diagnosed_by,
        notes=data.notes,
        is_active=data.is_active,
    )
    db.add(allergy)
    await db.commit()
    await db.refresh(allergy)

    audit_logger.log(
        user_id=current_user.id,
        action="create_allergy",
        resource_type="allergy",
        resource_id=allergy.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "allergen": data.allergen},
        success=True,
    )

    logger.info("Allergy created", user_id=current_user.id, allergy_id=allergy.id, ip=ip)
    return AllergyResponse.model_validate(allergy)


@router.get(
    "/allergies",
    response_model=AllergyListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_allergies(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AllergyListResponse:
    """List allergy records."""
    # If family_member_id provided, check authorization
    if family_member_id:
        member = await auth_service.check_family_member_access(family_member_id, current_user, PermissionGroups.VIEW_ONLY)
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
                detail="Access denied to this family member's data",
            )

    query = select(Allergy).where(Allergy.user_id == current_user.id)

    if family_member_id:
        query = query.where(Allergy.family_member_id == family_member_id)

    query = query.where(Allergy.is_deleted == False)
    query = query.order_by(Allergy.created_at.desc())

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Paginate
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    allergies = result.scalars().all()

    return AllergyListResponse(
        items=[AllergyResponse.model_validate(a) for a in allergies],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get(
    "/allergies/{allergy_id}",
    response_model=AllergyResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def get_allergy(
    allergy_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AllergyResponse:
    """Get a specific allergy record."""
    result = await db.execute(
        select(Allergy).where(Allergy.id == allergy_id)
    )
    allergy = result.scalar_one_or_none()

    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allergy record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(allergy.family_member_id, current_user, PermissionGroups.VIEW_ONLY)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this allergy record",
        )

    return AllergyResponse.model_validate(allergy)


@router.patch(
    "/allergies/{allergy_id}",
    response_model=AllergyResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}, 422: {"description": "Validation error"}},
)
async def update_allergy(
    request: Request,
    allergy_id: int,
    data: AllergyUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> AllergyResponse:
    """Update an allergy record."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Allergy).where(Allergy.id == allergy_id)
    )
    allergy = result.scalar_one_or_none()

    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allergy record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(allergy.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this allergy record",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "allergy_type" in update_data:
        update_data["allergen_category"] = update_data.pop("allergy_type")

    for field, value in update_data.items():
        setattr(allergy, field, value)

    allergy.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(allergy)

    audit_logger.log(
        user_id=current_user.id,
        action="update_allergy",
        resource_type="allergy",
        resource_id=allergy_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Allergy updated", user_id=current_user.id, allergy_id=allergy_id, ip=ip)
    return AllergyResponse.model_validate(allergy)


@router.delete(
    "/allergies/{allergy_id}",
    response_model=MessageResponse,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 404: {"description": "Not found"}},
)
async def delete_allergy(
    request: Request,
    allergy_id: int,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MessageResponse:
    """Delete an allergy record (soft delete)."""
    ip, user_agent = await get_client_info(request)

    result = await db.execute(
        select(Allergy).where(Allergy.id == allergy_id)
    )
    allergy = result.scalar_one_or_none()

    if not allergy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allergy record not found",
        )

    # Check access
    member = await auth_service.check_family_member_access(allergy.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this allergy record",
        )

    allergy.is_deleted = True
    allergy.deleted_at = datetime.utcnow()
    await db.commit()

    audit_logger.log(
        user_id=current_user.id,
        action="delete_allergy",
        resource_type="allergy",
        resource_id=allergy_id,
        ip_address=ip,
        user_agent=user_agent,
        success=True,
    )

    logger.info("Allergy deleted", user_id=current_user.id, allergy_id=allergy_id, ip=ip)
    return MessageResponse(message="Allergy record deleted successfully")


# Immunization Endpoints
@router.post(
    "/immunizations",
    response_model=ImmunizationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_immunization(
    request: Request,
    data: ImmunizationCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ImmunizationResponse:
    """Create a new immunization record."""
    ip, user_agent = await get_client_info(request)

    # Check authorization for family member access
    member = await auth_service.check_family_member_access(data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == data.family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this family member's data",
        )

    immunization = Immunization(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        vaccine_name=data.vaccine_name,
        date_administered=data.date_administered,
        dose_number=data.dose_number,
        lot_number=data.lot_number,
        provider=data.provider,
        notes=data.notes,
    )
    db.add(immunization)
    await db.commit()
    await db.refresh(immunization)

    audit_logger.log(
        user_id=current_user.id,
        action="create_immunization",
        resource_type="immunization",
        resource_id=immunization.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "vaccine": data.vaccine_name},
        success=True,
    )

    logger.info("Immunization created", user_id=current_user.id, immunization_id=immunization.id, ip=ip)
    return ImmunizationResponse.model_validate(immunization)


@router.get(
    "/immunizations",
    response_model=ImmunizationListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_immunizations(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ImmunizationListResponse:
    """List immunization records."""
    # If family_member_id provided, check authorization
    if family_member_id:
        member = await auth_service.check_family_member_access(family_member_id, current_user, PermissionGroups.VIEW_ONLY)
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
                detail="Access denied to this family member's data",
            )

    query = select(Immunization).where(Immunization.user_id == current_user.id)

    if family_member_id:
        query = query.where(Immunization.family_member_id == family_member_id)

    query = query.where(Immunization.is_deleted == False)
    query = query.order_by(Immunization.created_at.desc())

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    immunizations = result.scalars().all()

    return ImmunizationListResponse(
        items=[ImmunizationResponse.model_validate(i) for i in immunizations],
        total=total,
        page=page,
        per_page=per_page,
    )


# Procedure Endpoints
@router.post(
    "/procedures",
    response_model=ProcedureResponse,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Unauthorized"}, 403: {"description": "Forbidden"}, 422: {"description": "Validation error"}},
)
async def create_procedure(
    request: Request,
    data: ProcedureCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ProcedureResponse:
    """Create a new procedure record."""
    ip, user_agent = await get_client_info(request)

    # Check authorization for family member access
    member = await auth_service.check_family_member_access(data.family_member_id, current_user, PermissionGroups.HEALTH_RECORDS_ACCESS)
    if not member:
        result = await auth_service.db.execute(
            select(FamilyMember).where(FamilyMember.id == data.family_member_id)
        )
        exists = result.scalar_one_or_none()
        if not exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member not found",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this family member's data",
        )

    procedure = Procedure(
        user_id=current_user.id,
        family_member_id=data.family_member_id,
        name=data.name,
        date_performed=data.date_performed,
        provider=data.provider,
        notes=data.notes,
    )
    db.add(procedure)
    await db.commit()
    await db.refresh(procedure)

    audit_logger.log(
        user_id=current_user.id,
        action="create_procedure",
        resource_type="procedure",
        resource_id=procedure.id,
        ip_address=ip,
        user_agent=user_agent,
        details={"family_member_id": data.family_member_id, "procedure": data.name},
        success=True,
    )

    logger.info("Procedure created", user_id=current_user.id, procedure_id=procedure.id, ip=ip)
    return ProcedureResponse.model_validate(procedure)


@router.get(
    "/procedures",
    response_model=ProcedureListResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def list_procedures(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> ProcedureListResponse:
    """List procedure records."""
    # If family_member_id provided, check authorization
    if family_member_id:
        member = await auth_service.check_family_member_access(family_member_id, current_user, PermissionGroups.VIEW_ONLY)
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
                detail="Access denied to this family member's data",
            )

    query = select(Procedure).where(Procedure.user_id == current_user.id)

    if family_member_id:
        query = query.where(Procedure.family_member_id == family_member_id)

    query = query.where(Procedure.is_deleted == False)
    query = query.order_by(Procedure.created_at.desc())

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    procedures = result.scalars().all()

    return ProcedureListResponse(
        items=[ProcedureResponse.model_validate(p) for p in procedures],
        total=total,
        page=page,
        per_page=per_page,
    )


# Medical History Summary
@router.get(
    "/history",
    response_model=MedicalHistorySummaryResponse,
    responses={401: {"description": "Unauthorized"}},
)
async def get_medical_history_summary(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    family_member_id: Optional[int] = None,
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> MedicalHistorySummaryResponse:
    """Get medical history summary for a family member."""
    # If family_member_id provided, check access and filter
    if family_member_id:
        member = await auth_service.check_family_member_access(family_member_id, current_user, PermissionGroups.VIEW_ONLY)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this family member's medical records",
            )
        member_ids = [family_member_id]
    else:
        # Get all family members for current user
        member_result = await db.execute(
            select(FamilyMember).where(
                FamilyMember.user_id == current_user.id,
                FamilyMember.is_active == True,
                FamilyMember.is_deleted == False,
            )
        )
        members = member_result.scalars().all()
        member_ids = [m.id for m in members]

    if not member_ids:
        return MedicalHistorySummaryResponse()

    # Get conditions
    cond_result = await db.execute(
        select(MedicalHistory).where(
            MedicalHistory.family_member_id.in_(member_ids),
            MedicalHistory.is_deleted == False,
        ).order_by(MedicalHistory.created_at.desc())
    )
    conditions = cond_result.scalars().all()

    # Get allergies
    allergy_result = await db.execute(
        select(Allergy).where(
            Allergy.family_member_id.in_(member_ids),
            Allergy.is_deleted == False,
        ).order_by(Allergy.created_at.desc())
    )
    allergies = allergy_result.scalars().all()

    # Get immunizations
    imm_result = await db.execute(
        select(Immunization).where(
            Immunization.family_member_id.in_(member_ids),
            Immunization.is_deleted == False,
        ).order_by(Immunization.created_at.desc())
    )
    immunizations = imm_result.scalars().all()

    # Get procedures
    proc_result = await db.execute(
        select(Procedure).where(
            Procedure.family_member_id.in_(member_ids),
            Procedure.is_deleted == False,
        ).order_by(Procedure.created_at.desc())
    )
    procedures = proc_result.scalars().all()

    return MedicalHistorySummaryResponse(
        conditions=[ConditionResponse.model_validate(c) for c in conditions],
        allergies=[AllergyResponse.model_validate(a) for a in allergies],
        immunizations=[ImmunizationResponse.model_validate(i) for i in immunizations],
        procedures=[ProcedureResponse.model_validate(p) for p in procedures],
    )