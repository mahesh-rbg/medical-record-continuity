
from fastapi import Request

from sqlalchemy.orm import Session as DBSession

from app.models import PatientAccessGrant

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)


# ==================================================
# RECORD SUCCESSFUL PATIENT WORKSPACE ACCESS
# ==================================================


def audit_workspace_access(
    db: DBSession,
    *,
    request: Request,
    grant: PatientAccessGrant,
    resource_type: str,
    resource_id: int | None = None,
) -> None:

    create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=grant.doctor_id,
        target_patient_id=grant.patient_id,
        hospital_id=grant.hospital_id,
        session_id=grant.session_id,
        access_grant_id=grant.id,
        action=AuditAction.MEDICAL_RECORD_VIEWED,
        outcome="success",
        resource_type=resource_type,
        resource_id=resource_id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
