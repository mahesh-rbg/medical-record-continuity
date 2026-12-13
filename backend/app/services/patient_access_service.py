
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.core.config import settings
from app.core.security import (
    generate_challenge_id,
    generate_otp,
    hash_otp,
    verify_otp,
)
from app.database.mixins import utc_now
from app.models import (
    DoctorHospital,
    Hospital,
    OTPVerification,
    Patient,
    PatientAccessGrant,
    Session,
)
from app.services.session_service import (
    is_session_valid,
    lock_session,
    InvalidIdentityError,
)


# ==================================================
# 1. PATIENT ACCESS EXCEPTIONS
# ==================================================


class PatientAccessError(ValueError):
    pass


class PatientAccessCooldownError(PatientAccessError):
    pass


# ==================================================
# 2. DOCTOR SESSION LOCKING
# ==================================================


def lock_doctor_session(
    db: DBSession,
    session: Session,
) -> Session:

    try:
        session = lock_session(db, session)

    except InvalidIdentityError as exc:
        raise PatientAccessError(
            "Invalid doctor session."
        ) from exc

    if (
        session.role != "doctor"
        or session.doctor_id is None
        or not is_session_valid(db, session)
    ):
        raise PatientAccessError(
            "Invalid doctor session."
        )

    return session


# ==================================================
# 3. PATIENT LOOKUP
# ==================================================


def find_patient(db, dummy_aadhaar):

    if not dummy_aadhaar.startswith("0000"):
        return None

    return db.scalar(
        select(Patient).where(
            Patient.dummy_aadhaar == dummy_aadhaar,
            Patient.is_active.is_(True),
        )
    )


# ==================================================
# 4. DOCTOR AND HOSPITAL AUTHORIZATION
# ==================================================


def validate_doctor_context(
    db: DBSession,
    session: Session,
    hospital_id: int,
):

    if (
        session.role != "doctor"
        or session.doctor_id is None
        or not is_session_valid(db, session)
    ):
        raise PatientAccessError(
            "Invalid doctor session."
        )

    affiliation = db.scalar(
        select(DoctorHospital)
        .join(
            Hospital,
            Hospital.id == DoctorHospital.hospital_id,
        )
        .where(
            DoctorHospital.doctor_id == session.doctor_id,
            DoctorHospital.hospital_id == hospital_id,
            DoctorHospital.is_active.is_(True),
            Hospital.is_active.is_(True),
        )
    )

    if affiliation is None:
        raise PatientAccessError(
            "Invalid hospital affiliation."
        )

    return affiliation


# ==================================================
# 5. ACCESS REASON VALIDATION
# ==================================================


def validate_access_reason(reason: str) -> str:

    reason = reason.strip()

    if not 5 <= len(reason) <= 500:
        raise PatientAccessError(
            "Invalid access reason."
        )

    return reason


# ==================================================
# 6. PATIENT ROW LOCKING
# ==================================================


def lock_patient(db, patient_id):

    patient = db.scalar(
        select(Patient)
        .where(Patient.id == patient_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if (
        patient is None
        or not patient.is_active
        or not patient.dummy_aadhaar.startswith("0000")
    ):
        raise PatientAccessError(
            "Invalid patient."
        )

    return patient


# ==================================================
# 7. CREATE PATIENT ACCESS OTP
# ==================================================


def create_patient_access_otp(
    db: DBSession,
    *,
    session: Session,
    patient: Patient,
    hospital_id: int,
    access_reason: str,
):

    # Acquire the session lock before patient or OTP locks.
    session = lock_doctor_session(db, session)

    validate_doctor_context(
        db,
        session,
        hospital_id,
    )

    patient = lock_patient(db, patient.id)

    access_reason = validate_access_reason(
        access_reason
    )

    now = utc_now()

    filters = (
        OTPVerification.purpose == "patient_access",
        OTPVerification.patient_id == patient.id,
        OTPVerification.doctor_id == session.doctor_id,
    )

    latest = db.scalar(
        select(OTPVerification)
        .where(*filters)
        .order_by(
            OTPVerification.created_at.desc(),
            OTPVerification.id.desc(),
        )
        .limit(1)
        .with_for_update()
    )

    if latest is not None:

        elapsed = (
            now - latest.created_at
        ).total_seconds()

        if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            raise PatientAccessCooldownError(
                "OTP cooldown active."
            )

    previous = db.scalars(
        select(OTPVerification)
        .where(
            *filters,
            OTPVerification.consumed_at.is_(None),
            OTPVerification.invalidated_at.is_(None),
        )
        .with_for_update()
    ).all()

    for item in previous:
        item.invalidated_at = now

    otp = generate_otp()

    challenge_id = generate_challenge_id()

    expires_at = min(
        now + timedelta(
            minutes=settings.OTP_EXPIRY_MINUTES
        ),
        session.expires_at,
    )

    if expires_at <= now:
        raise PatientAccessError(
            "Session expired."
        )

    verification = OTPVerification(
        challenge_id=challenge_id,
        purpose="patient_access",
        patient_id=patient.id,
        doctor_id=session.doctor_id,
        session_id=session.id,
        hospital_id=hospital_id,
        access_reason=access_reason,
        otp_hash=hash_otp(
            otp=otp,
            challenge_id=challenge_id,
            purpose="patient_access",
        ),
        attempt_count=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        created_at=now,
        expires_at=expires_at,
    )

    db.add(verification)

    db.flush()

    return verification, otp


# ==================================================
# 8. VERIFY PATIENT ACCESS OTP
# ==================================================


def verify_patient_access_otp(
    db: DBSession,
    *,
    session: Session,
    challenge_id: str,
    otp: str,
    hospital_id: int,
    access_reason: str,
):

    # Acquire the session lock before patient or OTP locks.
    session = lock_doctor_session(db, session)

    validate_doctor_context(
        db,
        session,
        hospital_id,
    )

    access_reason = validate_access_reason(
        access_reason
    )

    candidate = db.scalar(
        select(OTPVerification).where(
            OTPVerification.challenge_id == challenge_id,
            OTPVerification.purpose == "patient_access",
            OTPVerification.session_id == session.id,
            OTPVerification.doctor_id == session.doctor_id,
            OTPVerification.hospital_id == hospital_id,
        )
    )

    if candidate is None:
        return None

    lock_patient(
        db,
        candidate.patient_id,
    )

    verification = db.scalar(
        select(OTPVerification)
        .where(
            OTPVerification.id == candidate.id
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if verification is None:
        return None

    now = utc_now()

    if (
        verification.access_reason != access_reason
        or verification.consumed_at is not None
        or verification.invalidated_at is not None
    ):
        return None

    if (
        verification.expires_at <= now
        or verification.attempt_count
        >= verification.max_attempts
    ):

        verification.invalidated_at = now

        db.flush()

        return None

    valid = verify_otp(
        otp=otp,
        challenge_id=verification.challenge_id,
        purpose="patient_access",
        expected_hash=verification.otp_hash,
    )

    if not valid:

        verification.attempt_count += 1

        if (
            verification.attempt_count
            >= verification.max_attempts
        ):
            verification.invalidated_at = now

        db.flush()

        return None

    verification.verified_at = now
    verification.consumed_at = now

    db.flush()

    return verification


# ==================================================
# 9. CREATE TEMPORARY PATIENT ACCESS GRANT
# ==================================================


def create_access_grant(
    db: DBSession,
    *,
    session: Session,
    patient: Patient,
    hospital_id: int,
    access_reason: str,
    verification_method: str,
    otp_verification=None,
    verified_dob=None,
):

    # Acquire the session lock before patient or grant locks.
    session = lock_doctor_session(db, session)

    validate_doctor_context(
        db,
        session,
        hospital_id,
    )

    patient = lock_patient(
        db,
        patient.id,
    )

    access_reason = validate_access_reason(
        access_reason
    )

    now = utc_now()

    # ----------------------------------------------
    # Date of birth verification
    # ----------------------------------------------

    if verification_method == "dob":

        if (
            not settings.ALLOW_DOB_AUTHENTICATION
            or verified_dob != patient.date_of_birth
            or otp_verification is not None
        ):
            raise PatientAccessError(
                "Patient verification failed."
            )

    # ----------------------------------------------
    # OTP verification
    # ----------------------------------------------

    elif verification_method == "otp":

        if (
            otp_verification is None
            or otp_verification.purpose != "patient_access"
            or otp_verification.patient_id != patient.id
            or otp_verification.doctor_id != session.doctor_id
            or otp_verification.session_id != session.id
            or otp_verification.hospital_id != hospital_id
            or otp_verification.access_reason != access_reason
            or otp_verification.verified_at is None
            or otp_verification.consumed_at is None
            or otp_verification.invalidated_at is not None
            or otp_verification.expires_at <= now
        ):
            raise PatientAccessError(
                "Invalid OTP verification."
            )

        existing = db.scalar(
            select(PatientAccessGrant).where(
                PatientAccessGrant.otp_verification_id
                == otp_verification.id
            )
        )

        if existing is not None:
            raise PatientAccessError(
                "OTP already used."
            )

    # ----------------------------------------------
    # Unsupported verification method
    # ----------------------------------------------

    else:

        raise PatientAccessError(
            "Invalid verification method."
        )

    # ----------------------------------------------
    # Calculate grant expiration
    # ----------------------------------------------

    expires_at = min(
        now + timedelta(
            minutes=settings.PATIENT_ACCESS_MINUTES
        ),
        session.expires_at,
    )

    if expires_at <= now:
        raise PatientAccessError(
            "Session expired."
        )

    # ----------------------------------------------
    # Revoke previous grants for the same context
    # ----------------------------------------------

    previous_grants = db.scalars(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.patient_id == patient.id,
            PatientAccessGrant.hospital_id == hospital_id,
            PatientAccessGrant.revoked_at.is_(None),
        )
        .with_for_update()
    ).all()

    for previous in previous_grants:

        previous.revoked_at = now

        previous.revocation_reason = (
            "Replaced by new grant"
        )

    # ----------------------------------------------
    # Create the new access grant
    # ----------------------------------------------

    grant = PatientAccessGrant(
        patient_id=patient.id,
        doctor_id=session.doctor_id,
        hospital_id=hospital_id,
        session_id=session.id,
        verification_method=verification_method,
        otp_verification_id=(
            otp_verification.id
            if otp_verification is not None
            else None
        ),
        access_reason=access_reason,
        created_at=now,
        expires_at=expires_at,
    )

    db.add(grant)

    db.flush()

    return grant


# ==================================================
# 10. VALIDATE PATIENT ACCESS GRANT
# ==================================================


def is_access_grant_valid(
    db: DBSession,
    grant: PatientAccessGrant,
    session: Session,
):

    if (
        grant.revoked_at is not None
        or grant.expires_at <= utc_now()
        or grant.session_id != session.id
        or grant.doctor_id != session.doctor_id
    ):
        return False

    try:

        validate_doctor_context(
            db,
            session,
            grant.hospital_id,
        )

    except PatientAccessError:

        return False

    patient = db.get(
        Patient,
        grant.patient_id,
    )

    return bool(
        patient
        and patient.is_active
        and patient.dummy_aadhaar.startswith("0000")
    )


# ==================================================
# 11. GET A SPECIFIC ACTIVE ACCESS GRANT
# ==================================================


def get_active_access_grant(
    db: DBSession,
    *,
    session: Session,
    grant_id: int,
):

    grant = db.scalar(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.id == grant_id,
            PatientAccessGrant.session_id == session.id,
        )
        .execution_options(populate_existing=True)
    )

    if grant is None:
        return None

    if not is_access_grant_valid(
        db,
        grant,
        session,
    ):
        return None

    return grant


# ==================================================
# 12. LIST ALL ACTIVE ACCESS GRANTS
# ==================================================


def list_active_access_grants(
    db,
    session,
):

    grants = db.scalars(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.doctor_id == session.doctor_id,
            PatientAccessGrant.revoked_at.is_(None),
            PatientAccessGrant.expires_at > utc_now(),
        )
        .order_by(
            PatientAccessGrant.created_at.desc()
        )
    ).all()

    return [
        grant
        for grant in grants
        if is_access_grant_valid(
            db,
            grant,
            session,
        )
    ]


# ==================================================
# 13. TRANSACTION-PROTECTED ACCESS GRANT
# ==================================================


def get_locked_access_grant(
    db: DBSession,
    *,
    session: Session,
    grant_id: int,
) -> PatientAccessGrant | None:

    # Acquire the session lock first.
    try:

        session = lock_doctor_session(
            db,
            session,
        )

    except PatientAccessError:

        return None

    # Acquire the access grant lock.
    grant = db.scalar(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.id == grant_id,
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.doctor_id == session.doctor_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if grant is None:
        return None

    # Revalidate authorization while locks are held.
    if not is_access_grant_valid(
        db,
        grant,
        session,
    ):
        return None

    return grant
