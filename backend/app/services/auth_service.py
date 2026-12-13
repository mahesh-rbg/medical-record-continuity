
from fastapi import Request, Response

from sqlalchemy.orm import Session as DBSession

from app.core.cookies import set_auth_cookies

from app.models.patient import Patient

from app.schemas.auth import (
    AuthenticationResponse,
    PatientIdentityResponse,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
    generate_request_id,
)

from app.services.session_service import (
    create_session,
)

from sqlalchemy import select

from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.doctor_hospital import DoctorHospital

from app.schemas.auth import (
    DoctorIdentityResponse,
    HospitalAffiliationResponse,
)

from app.services.session_service import (
    InvalidIdentityError,
)


# ==========================================
# Request context
# ==========================================

def get_client_ip(
    request: Request,
) -> str | None:

    if request.client is None:
        return None

    from ipaddress import ip_address

    try:

        return str(
            ip_address(request.client.host)
        )

    except ValueError:

        return None


def get_request_id(request: Request) -> str:

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    if request_id is None:

        request_id = generate_request_id()

        request.state.request_id = request_id

    return request_id


# ==========================================
# Failed authentication audit
# ==========================================

def record_auth_failure(
    db: DBSession,
    request: Request,
    *,
    action: AuditAction,
    reason_code: str,
    target_patient_id: int | None = None,
    purpose: str = "patient_login",
) -> None:

    create_audit_log(
        db,
        actor_type="anonymous",
        target_patient_id=target_patient_id,
        action=action,
        outcome="failure",
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "purpose": purpose,
            "reason_code": reason_code,
        },
    )


# ==========================================
# Complete patient authentication
# ==========================================

def complete_patient_authentication(
    db: DBSession,
    request: Request,
    response: Response,
    *,
    patient: Patient,
    verification_method: str,
) -> AuthenticationResponse:

    credentials = create_session(
        db,
        role="patient",
        patient_id=patient.id,
        ip_address=get_client_ip(request),
    )

    session = credentials.session

    request_id = get_request_id(request)

    # Record successful login.

    create_audit_log(
        db,
        actor_type="patient",
        actor_patient_id=patient.id,
        target_patient_id=patient.id,
        session_id=session.id,
        action=AuditAction.PATIENT_LOGIN,
        outcome="success",
        client_ip=get_client_ip(request),
        request_id=request_id,
        event_metadata={
            "verification_method": (
                verification_method
            ),
            "role": "patient",
        },
    )

    # Record session creation.

    create_audit_log(
        db,
        actor_type="patient",
        actor_patient_id=patient.id,
        target_patient_id=patient.id,
        session_id=session.id,
        action=AuditAction.SESSION_CREATED,
        outcome="success",
        resource_type="session",
        resource_id=session.id,
        client_ip=get_client_ip(request),
        request_id=request_id,
        event_metadata={
            "role": "patient",
        },
    )

    result = AuthenticationResponse(
        authenticated=True,
        role="patient",
        expires_at=session.expires_at,
        patient=PatientIdentityResponse(
            patient_code=patient.patient_code,
            full_name=patient.full_name,
        ),
    )

    set_auth_cookies(
        response,
        session_token=credentials.session_token,
        csrf_token=credentials.csrf_token,
        expires_at=session.expires_at,
    )

    response.headers["Cache-Control"] = "no-store"

    # Session, OTP consumption and audit events
    # are committed in one transaction.

    db.commit()

    return result


# ==========================================
# Retrieve active doctor hospital affiliations
# ==========================================

def get_doctor_hospital_affiliations(
    db: DBSession,
    doctor_id: int,
) -> list[HospitalAffiliationResponse]:

    statement = (
        select(DoctorHospital, Hospital)
        .join(
            Hospital,
            DoctorHospital.hospital_id == Hospital.id,
        )
        .where(
            DoctorHospital.doctor_id == doctor_id,
            DoctorHospital.is_active.is_(True),
            Hospital.is_active.is_(True),
        )
        .order_by(
            Hospital.name,
            Hospital.id,
        )
    )

    rows = db.execute(statement).all()

    return [
        HospitalAffiliationResponse(
            hospital_id=hospital.id,
            hospital_code=hospital.hospital_code,
            hospital_name=hospital.name,
            department=affiliation.department,
            designation=affiliation.designation,
        )
        for affiliation, hospital in rows
    ]


# ==========================================
# Complete doctor authentication
# ==========================================

def complete_doctor_authentication(
    db: DBSession,
    request: Request,
    response: Response,
    *,
    doctor: Doctor,
) -> AuthenticationResponse:

    hospitals = get_doctor_hospital_affiliations(
        db,
        doctor.id,
    )

    if not hospitals:

        raise InvalidIdentityError(
            "Doctor has no active hospital affiliation."
        )

    credentials = create_session(
        db,
        role="doctor",
        doctor_id=doctor.id,
        ip_address=get_client_ip(request),
    )

    session = credentials.session

    request_id = get_request_id(request)

    # Record successful doctor login.

    create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=doctor.id,
        session_id=session.id,
        action=AuditAction.DOCTOR_LOGIN,
        outcome="success",
        client_ip=get_client_ip(request),
        request_id=request_id,
        event_metadata={
            "verification_method": "otp",
            "role": "doctor",
        },
    )

    # Record session creation.

    create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=doctor.id,
        session_id=session.id,
        action=AuditAction.SESSION_CREATED,
        outcome="success",
        resource_type="session",
        resource_id=session.id,
        client_ip=get_client_ip(request),
        request_id=request_id,
        event_metadata={
            "role": "doctor",
        },
    )

    result = AuthenticationResponse(
        authenticated=True,
        role="doctor",
        expires_at=session.expires_at,
        doctor=DoctorIdentityResponse(
            doctor_code=doctor.doctor_code,
            full_name=doctor.full_name,
            specialization=doctor.specialization,
            is_verified=doctor.is_verified,
        ),
        hospitals=hospitals,
        message="Authentication successful.",
    )

    set_auth_cookies(
        response,
        session_token=credentials.session_token,
        csrf_token=credentials.csrf_token,
        expires_at=session.expires_at,
    )

    response.headers["Cache-Control"] = "no-store"

    db.commit()

    return result
