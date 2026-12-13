
from fastapi import Request
from sqlalchemy.orm import Session as DBSession

from app.dependencies.clinical import (
    ClinicalContext,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)


def audit_clinical_operation(
    db: DBSession,
    *,
    request: Request,
    context: ClinicalContext,
    action: AuditAction,
    resource_type: str,
    resource_id: int | None = None,
):
    return create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=context.doctor.id,
        target_patient_id=context.patient.id,
        hospital_id=context.hospital.id,
        session_id=context.session.id,
        access_grant_id=context.grant.id,
        action=action,
        outcome="success",
        resource_type=resource_type,
        resource_id=resource_id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
