
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal

from sqlalchemy import select, update
from sqlalchemy.orm import Session as DBSession

from app.core.config import settings

from app.core.security import (
    generate_session_token,
    generate_csrf_token,
    hash_token,
    verify_token,
)

from app.database.mixins import utc_now

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.doctor_hospital import DoctorHospital
from app.models.session import Session
from app.models.patient_access_grant import PatientAccessGrant


UserRole = Literal["patient", "doctor"]


# ==========================================
# Session exceptions
# ==========================================

class SessionServiceError(Exception):
    pass


class InvalidIdentityError(SessionServiceError):
    pass


# ==========================================
# Generated session credentials
# ==========================================

@dataclass(frozen=True, slots=True)
class SessionCredentials:

    session: Session

    session_token: str = field(repr=False)

    csrf_token: str = field(repr=False)


# ==========================================
# Identity eligibility
# ==========================================

def is_patient_eligible(
    db: DBSession,
    patient_id: int,
) -> bool:

    patient = db.get(Patient, patient_id)

    return (
        patient is not None
        and patient.is_active
    )


def is_doctor_eligible(
    db: DBSession,
    doctor_id: int,
) -> bool:

    doctor = db.get(Doctor, doctor_id)

    if (
        doctor is None
        or not doctor.is_active
        or not doctor.is_verified
    ):
        return False

    statement = (
        select(DoctorHospital.id)
        .join(
            Hospital,
            Hospital.id == DoctorHospital.hospital_id,
        )
        .where(
            DoctorHospital.doctor_id == doctor_id,
            DoctorHospital.is_active.is_(True),
            Hospital.is_active.is_(True),
        )
        .limit(1)
    )

    return db.scalar(statement) is not None


# ==========================================
# Session creation
# ==========================================

def create_session(
    db: DBSession,
    *,
    role: UserRole,
    patient_id: int | None = None,
    doctor_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> SessionCredentials:

    if role == "patient":

        if patient_id is None or doctor_id is not None:
            raise InvalidIdentityError(
                "Invalid patient session identity."
            )

        if not is_patient_eligible(db, patient_id):
            raise InvalidIdentityError(
                "Patient is not eligible."
            )

        duration = timedelta(
            hours=settings.PATIENT_SESSION_HOURS
        )

    elif role == "doctor":

        if doctor_id is None or patient_id is not None:
            raise InvalidIdentityError(
                "Invalid doctor session identity."
            )

        if not is_doctor_eligible(db, doctor_id):
            raise InvalidIdentityError(
                "Doctor is not eligible."
            )

        duration = timedelta(
            hours=settings.DOCTOR_SESSION_HOURS
        )

    else:
        raise InvalidIdentityError(
            "Invalid session role."
        )

    now = utc_now()

    session_token = generate_session_token()
    csrf_token = generate_csrf_token()

    session = Session(
        token_hash=hash_token(session_token),
        csrf_token_hash=hash_token(csrf_token),
        role=role,
        patient_id=patient_id,
        doctor_id=doctor_id,
        created_at=now,
        expires_at=now + duration,
        last_activity_at=now,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    db.add(session)
    db.flush()

    return SessionCredentials(
        session=session,
        session_token=session_token,
        csrf_token=csrf_token,
    )


# ==========================================
# Session validity
# ==========================================

def is_session_valid(
    db: DBSession,
    session: Session,
) -> bool:

    if session.revoked_at is not None:
        return False

    if session.expires_at <= utc_now():
        return False

    if session.role == "patient":

        return (
            session.patient_id is not None
            and session.doctor_id is None
            and is_patient_eligible(
                db, session.patient_id
            )
        )

    if session.role == "doctor":

        return (
            session.doctor_id is not None
            and session.patient_id is None
            and is_doctor_eligible(
                db, session.doctor_id
            )
        )

    return False


# ==========================================
# Session retrieval
# ==========================================

def get_session_by_token(
    db: DBSession,
    token: str | None,
) -> Session | None:

    if not isinstance(token, str) or not token:
        return None

    if len(token) > 128:
        return None

    statement = select(Session).where(
        Session.token_hash == hash_token(token)
    )

    session = db.scalar(statement)

    if session is None:
        return None

    if not is_session_valid(db, session):
        return None

    return session


# ==========================================
# CSRF verification
# ==========================================

def validate_csrf_token(
    session: Session,
    csrf_token: str | None,
) -> bool:

    if not isinstance(csrf_token, str):
        return False

    if not csrf_token or len(csrf_token) > 128:
        return False

    if session.revoked_at is not None:
        return False

    if session.expires_at <= utc_now():
        return False

    return verify_token(
        csrf_token,
        session.csrf_token_hash,
    )


# ==========================================
# Session activity tracking
# ==========================================

def update_session_activity(
    db: DBSession,
    session: Session,
) -> None:

    if not is_session_valid(db, session):
        return

    session.last_activity_at = utc_now()

    db.flush()


def lock_session(
    db: DBSession,
    session: Session,
) -> Session:

    locked_session = db.scalar(
        select(Session)
        .where(Session.id == session.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if locked_session is None:
        raise InvalidIdentityError(
            "Session does not exist."
        )

    return locked_session



# ==========================================
# Session revocation
# ==========================================



def revoke_session(
    db: DBSession,
    session: Session,
    *,
    reason: str = "User logout",
) -> None:

    # Acquire the session row lock before revocation.
    session = lock_session(db, session)

    # Match the existing MySQL DATETIME precision.
    now = utc_now().replace(microsecond=0)

    # Preserve the original revocation timestamp.
    if session.revoked_at is None:
        session.revoked_at = now

    db.flush()

    # Revoke all remaining patient access grants
    # associated with this session.
    statement = (
        update(PatientAccessGrant)
        .where(
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.revoked_at.is_(None),
        )
        .values(
            revoked_at=now,
            revocation_reason=reason,
        )
    )

    db.execute(statement)

    db.flush()
