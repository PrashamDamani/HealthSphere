"""
HealthSphere 2.0 - Centralized Authorization Module
Reusable dependencies and service functions for resource-level authorization.
"""
from typing import Optional, List, TYPE_CHECKING
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.v1.auth import get_current_user
from app.models.user import User
from app.models.family import FamilyMember, FamilyPermission
from app.models import PermissionType

if TYPE_CHECKING:
    from app.models.medical import MedicalHistory, Allergy
    from app.models.medication import Medication, MedicationAdherence
    from app.models.document import Document
    from app.models.symptom import SymptomAssessment
    from app.models.wellness import WellnessLog
    from app.models.appointment import Appointment, Doctor
    from app.models.emergency import EmergencyContact, EmergencyMedicalId, EmergencyEvent
    from app.models.notification import Notification
    from app.models.audit import AuditLog


class AuthorizationService:
    """Centralized authorization logic for resource access control."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_family_member_access(
        self,
        member_id: int,
        current_user: User,
        permission_types: Optional[List[PermissionType]] = None,
    ) -> Optional[FamilyMember]:
        """
        Check if user has access to a family member's data.

        Args:
            member_id: Family member ID to check access for
            current_user: Current authenticated user
            permission_types: Required permission types (defaults to view/health_records/caretaker)

        Returns:
            FamilyMember if access granted, None otherwise
        """
        if permission_types is None:
            permission_types = [PermissionType.VIEW, PermissionType.HEALTH_RECORDS, PermissionType.CARETAKER]

        # Check if member belongs to user (owner)
        result = await self.db.execute(
            select(FamilyMember).where(
                FamilyMember.id == member_id,
                FamilyMember.user_id == current_user.id,
                FamilyMember.is_deleted == False,
                FamilyMember.is_active == True,
            )
        )
        member = result.scalar_one_or_none()
        if member:
            return member

        # Check if user has permission via FamilyPermission
        perm_result = await self.db.execute(
            select(FamilyPermission).join(FamilyMember).where(
                FamilyPermission.family_member_id == member_id,
                FamilyPermission.granted_to_user_id == current_user.id,
                FamilyPermission.revoked_at == None,
                FamilyPermission.permission_type.in_(permission_types),
                FamilyMember.is_deleted == False,
                FamilyMember.is_active == True,
            )
        )
        permission = perm_result.scalar_one_or_none()
        if permission:
            member_result = await self.db.execute(
                select(FamilyMember).where(FamilyMember.id == member_id)
            )
            return member_result.scalar_one_or_none()

        return None

    async def check_ownership(
        self,
        resource_user_id: int,
        current_user: User,
    ) -> bool:
        """Check if current user owns the resource."""
        return resource_user_id == current_user.id

    async def check_role_access(
        self,
        current_user: User,
        allowed_roles: List[str],
    ) -> bool:
        """Check if current user has one of the allowed roles."""
        return current_user.role in allowed_roles

    async def check_doctor_access(
        self,
        doctor_id: int,
        current_user: User,
    ) -> bool:
        """Check if user owns the doctor record."""
        from app.models.appointment import Doctor
        result = await self.db.execute(
            select(Doctor).where(
                Doctor.id == doctor_id,
                Doctor.user_id == current_user.id,
            )
        )
        return result.scalar_one_or_none() is not None


async def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthorizationService:
    """Dependency to get authorization service."""
    return AuthorizationService(db)


# Permission type groups for common use cases
class PermissionGroups:
    """Common permission type groups for resource access."""

    VIEW_ONLY = [PermissionType.VIEW]
    MEDICATION_ACCESS = [PermissionType.VIEW, PermissionType.MEDICATION, PermissionType.HEALTH_RECORDS, PermissionType.CARETAKER]
    HEALTH_RECORDS_ACCESS = [PermissionType.VIEW, PermissionType.HEALTH_RECORDS, PermissionType.CARETAKER]
    FULL_CARETAKER = [PermissionType.CARETAKER]
    ALL_PERMISSIONS = [PermissionType.VIEW, PermissionType.MEDICATION, PermissionType.HEALTH_RECORDS, PermissionType.CARETAKER]


def require_family_member_access_factory(permission_types: List[PermissionType]):
    """Factory to create a dependency with specific permission types."""
    async def dependency(
        family_member_id: int,
        current_user: User = Depends(get_current_user),
        auth_service: AuthorizationService = Depends(get_auth_service),
    ) -> FamilyMember:
        member = await auth_service.check_family_member_access(family_member_id, current_user, permission_types)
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
        return member
    return dependency


# Pre-built dependencies for common permission groups
require_family_member_view = require_family_member_access_factory(PermissionGroups.VIEW_ONLY)
require_family_member_health_records = require_family_member_access_factory(PermissionGroups.HEALTH_RECORDS_ACCESS)
require_family_member_medication = require_family_member_access_factory(PermissionGroups.MEDICATION_ACCESS)
require_family_member_caretaker = require_family_member_access_factory(PermissionGroups.FULL_CARETAKER)


async def require_ownership(
    resource_user_id: int,
    current_user: User = Depends(get_current_user),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> bool:
    """Dependency that enforces resource ownership."""
    if not await auth_service.check_ownership(resource_user_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not the resource owner",
        )
    return True


async def require_role(
    allowed_roles: List[str],
    current_user: User = Depends(get_current_user),
) -> bool:
    """Dependency that enforces role-based access."""
    if current_user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: requires one of roles {allowed_roles}",
        )
    return True


async def require_doctor_access(
    doctor_id: int,
    current_user: User = Depends(get_current_user),
    auth_service: AuthorizationService = Depends(get_auth_service),
) -> bool:
    """Dependency that enforces doctor ownership."""
    if not await auth_service.check_doctor_access(doctor_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: not the doctor's owner",
        )
    return True