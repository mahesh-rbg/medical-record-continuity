
from typing import Annotated

from fastapi import (
    Depends,
    HTTPException,
    Request,
    status,
)

from sqlalchemy.orm import Session as DBSession

from app.core.config import settings

from app.database.session import get_db

from app.models.session import Session
from app.models.patient import Patient
from app.models.doctor import Doctor

from app.services.session_service import (
    get_session_by_token,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)


# ==========================================
# Database dependency
# ==========================================

DatabaseSession = Annotated[
    DBSession,
    Depends(get_db),
]


# ==========================================
# Authentication and authorization errors
# ==========================================

def authentication_required():

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
        headers={
            "Cache-Control": "no-store",
        },
    )


def permission_denied():

    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Permission denied.",
        headers={
            "Cache-Control": "no-store",
        },
    )


# ==========================================
# Security denial audit logging
# ==========================================

def record_security_denial(
    db: DBSession,
    request: Request,
    *,
    session: Session | None = None,
    action: AuditAction = (
        AuditAction.AUTHORIZATION_DENIED
    ),
    reason_code: str = "unauthorized",
):

    actor_type = "anonymous"

    actor_patient_id = None
    actor_doctor_id = None
    session_id = None

    if session is not None:

        actor_type = session.role

        actor_patient_id = session.patient_id

        actor_doctor_id = session.doctor_id

        session_id = session.id

    create_audit_log(
        db,
        actor_type=actor_type,
        actor_patient_id=actor_patient_id,
        actor_doctor_id=actor_doctor_id,
        session_id=session_id,
        action=action,
        outcome="denied",
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "reason_code": reason_code,
        },
    )

    # Persist the denial before raising an
    # HTTP exception in the calling dependency.

    db.commit()


# ==========================================
# Optional session authentication
# ==========================================

def get_optional_session(
    request: Request,
    db: DatabaseSession,
) -> Session | None:

    raw_token = request.cookies.get(
        settings.SESSION_COOKIE_NAME
    )

    if not raw_token:

        return None

    return get_session_by_token(
        db,
        raw_token,
    )


OptionalSession = Annotated[
    Session | None,
    Depends(get_optional_session),
]


# ==========================================
# Required session authentication
# ==========================================

def require_authenticated_session(
    request: Request,
    db: DatabaseSession,
    session: OptionalSession,
) -> Session:

    if session is None:

        record_security_denial(
            db,
            request,
            reason_code="invalid_session",
        )

        raise authentication_required()

    return session


AuthenticatedSession = Annotated[
    Session,
    Depends(require_authenticated_session),
]


# ==========================================
# Patient-only session dependency
# ==========================================

def require_patient_session(
    request: Request,
    db: DatabaseSession,
    session: AuthenticatedSession,
) -> Session:

    if (
        session.role != "patient"
        or session.patient_id is None
    ):

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    return session


PatientSession = Annotated[
    Session,
    Depends(require_patient_session),
]


# ==========================================
# Doctor-only session dependency
# ==========================================

def require_doctor_session(
    request: Request,
    db: DatabaseSession,
    session: AuthenticatedSession,
) -> Session:

    if (
        session.role != "doctor"
        or session.doctor_id is None
    ):

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    return session


DoctorSession = Annotated[
    Session,
    Depends(require_doctor_session),
]


# ==========================================
# Retrieve authenticated patient
# ==========================================

def get_current_patient(
    request: Request,
    db: DatabaseSession,
    session: PatientSession,
) -> Patient:

    patient = db.get(
        Patient,
        session.patient_id,
    )

    if (
        patient is None
        or not patient.is_active
    ):

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="inactive_account",
        )

        raise authentication_required()

    return patient


CurrentPatient = Annotated[
    Patient,
    Depends(get_current_patient),
]


# ==========================================
# Retrieve authenticated doctor
# ==========================================

def get_current_doctor(
    request: Request,
    db: DatabaseSession,
    session: DoctorSession,
) -> Doctor:

    doctor = db.get(
        Doctor,
        session.doctor_id,
    )

    if (
        doctor is None
        or not doctor.is_active
        or not doctor.is_verified
    ):

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="inactive_account",
        )

        raise authentication_required()

    return doctor


CurrentDoctor = Annotated[
    Doctor,
    Depends(get_current_doctor),
]
