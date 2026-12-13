
from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    Response,
    status,
)

from app.core.config import settings
from app.core.security import generate_challenge_id
from app.database.mixins import utc_now
from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
    permission_denied,
)
from app.dependencies.csrf import CSRFProtectedSession
from app.dependencies.patient_access import (
    AuthorizedPatientAccess,
)
from app.models import Patient

from app.schemas.auth import (
    OTPChallengeResponse,
    PatientAccessDOBRequest,
    PatientAccessOTPRequest,
    PatientAccessOTPVerifyRequest,
    PatientAccessGrantResponse,
    PatientIdentityResponse,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.otp_delivery import (
    deliver_otp,
    OTPDeliveryError,
)

from app.services.patient_access_service import (
    PatientAccessError,
    PatientAccessCooldownError,
    find_patient,
    validate_doctor_context,
    create_patient_access_otp,
    verify_patient_access_otp,
    create_access_grant,
    list_active_access_grants,
)

from datetime import timedelta


router = APIRouter(
    prefix="/api/auth/doctor/patient-access",
    tags=["Patient Access Authorization"],
)


def verification_failed():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Patient verification failed.",
        headers={"Cache-Control": "no-store"},
    )


def require_doctor(session):
    if (
        session.role != "doctor"
        or session.doctor_id is None
    ):
        raise permission_denied()


def audit_event(
    db,
    request,
    session,
    *,
    action,
    outcome,
    patient_id=None,
    hospital_id=None,
    grant_id=None,
    metadata=None,
):
    create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=session.doctor_id,
        target_patient_id=patient_id,
        hospital_id=hospital_id,
        session_id=session.id,
        access_grant_id=grant_id,
        action=action,
        outcome=outcome,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata=metadata,
    )


def validate_hospital(
    db,
    request,
    session,
    hospital_id,
):
    require_doctor(session)

    try:
        validate_doctor_context(
            db,
            session,
            hospital_id,
        )

    except PatientAccessError:
        audit_event(
            db,
            request,
            session,
            action=AuditAction.AUTHORIZATION_DENIED,
            outcome="denied",
            metadata={
                "reason_code": "invalid_affiliation"
            },
        )

        db.commit()

        raise permission_denied()


def build_grant_response(db, grant):
    patient = db.get(
        Patient,
        grant.patient_id,
    )

    return PatientAccessGrantResponse(
        grant_id=grant.id,
        patient=PatientIdentityResponse.model_validate(
            patient
        ),
        hospital_id=grant.hospital_id,
        verification_method=grant.verification_method,
        access_reason=grant.access_reason,
        expires_at=grant.expires_at,
        message="Patient access granted.",
    )


def build_challenge_response(
    challenge_id,
    expires_at,
):
    remaining = max(
        1,
        int(
            (
                expires_at - utc_now()
            ).total_seconds()
        ),
    )

    return OTPChallengeResponse(
        challenge_id=challenge_id,
        expires_at=expires_at,
        expires_in_seconds=remaining,
        resend_after_seconds=(
            settings.OTP_RESEND_COOLDOWN_SECONDS
        ),
        message=(
            "If the patient is eligible, "
            "an OTP will be issued."
        ),
    )


def dummy_challenge_response():
    return build_challenge_response(
        generate_challenge_id(),
        utc_now() + timedelta(
            minutes=settings.OTP_EXPIRY_MINUTES
        ),
    )


def deny_patient_access(
    db,
    request,
    session,
    hospital_id,
    *,
    patient_id=None,
    method,
):
    audit_event(
        db,
        request,
        session,
        action=AuditAction.PATIENT_ACCESS_DENIED,
        outcome="denied",
        patient_id=patient_id,
        hospital_id=hospital_id,
        metadata={
            "verification_method": method,
            "reason_code": "invalid_credentials",
        },
    )

    db.commit()


def complete_grant(
    db,
    request,
    response,
    session,
    grant,
):
    audit_event(
        db,
        request,
        session,
        action=AuditAction.PATIENT_ACCESS_GRANTED,
        outcome="success",
        patient_id=grant.patient_id,
        hospital_id=grant.hospital_id,
        grant_id=grant.id,
        metadata={
            "verification_method": (
                grant.verification_method
            )
        },
    )

    result = build_grant_response(
        db,
        grant,
    )

    response.headers["Cache-Control"] = "no-store"

    db.commit()

    return result


# ==================================================
# 1. PATIENT ACCESS USING DATE OF BIRTH
# ==================================================


@router.post(
    "/dob",
    response_model=PatientAccessGrantResponse,
)
def access_using_dob(
    payload: PatientAccessDOBRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    validate_hospital(
        db,
        request,
        session,
        payload.hospital_id,
    )

    if not settings.ALLOW_DOB_AUTHENTICATION:
        raise permission_denied()

    patient = find_patient(
        db,
        payload.dummy_aadhaar,
    )

    if (
        patient is None
        or patient.date_of_birth
        != payload.date_of_birth
    ):
        deny_patient_access(
            db,
            request,
            session,
            payload.hospital_id,
            patient_id=(
                patient.id if patient else None
            ),
            method="dob",
        )

        raise verification_failed()

    try:
        grant = create_access_grant(
            db,
            session=session,
            patient=patient,
            hospital_id=payload.hospital_id,
            access_reason=payload.access_reason,
            verification_method="dob",
            verified_dob=payload.date_of_birth,
        )

    except PatientAccessError:
        db.rollback()
        raise verification_failed()

    return complete_grant(
        db,
        request,
        response,
        session,
        grant,
    )


# ==================================================
# 2. REQUEST PATIENT ACCESS OTP
# ==================================================


@router.post(
    "/otp/request",
    response_model=OTPChallengeResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_patient_access_otp(
    payload: PatientAccessOTPRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    response.headers["Cache-Control"] = "no-store"

    validate_hospital(
        db,
        request,
        session,
        payload.hospital_id,
    )

    patient = find_patient(
        db,
        payload.dummy_aadhaar,
    )

    if patient is None:
        deny_patient_access(
            db,
            request,
            session,
            payload.hospital_id,
            method="otp",
        )

        return dummy_challenge_response()

    try:
        verification, otp = (
            create_patient_access_otp(
                db,
                session=session,
                patient=patient,
                hospital_id=payload.hospital_id,
                access_reason=payload.access_reason,
            )
        )

    except PatientAccessCooldownError:
        audit_event(
            db,
            request,
            session,
            action=AuditAction.OTP_REQUESTED,
            outcome="denied",
            patient_id=patient.id,
            hospital_id=payload.hospital_id,
            metadata={
                "purpose": "patient_access",
                "reason_code": "cooldown",
            },
        )

        db.commit()

        return dummy_challenge_response()

    except PatientAccessError:
        db.rollback()

        return dummy_challenge_response()

    try:
        deliver_otp(
            otp=otp,
            challenge_id=verification.challenge_id,
        )

    except OTPDeliveryError:
        verification.invalidated_at = utc_now()

        audit_event(
            db,
            request,
            session,
            action=AuditAction.OTP_REQUESTED,
            outcome="failure",
            patient_id=patient.id,
            hospital_id=payload.hospital_id,
            metadata={
                "purpose": "patient_access",
                "reason_code": "delivery_failed",
            },
        )

        db.commit()

        return dummy_challenge_response()

    audit_event(
        db,
        request,
        session,
        action=AuditAction.OTP_REQUESTED,
        outcome="success",
        patient_id=patient.id,
        hospital_id=payload.hospital_id,
        metadata={
            "purpose": "patient_access",
            "simulation": (
                settings.OTP_SIMULATION_ENABLED
            ),
        },
    )

    result = build_challenge_response(
        verification.challenge_id,
        verification.expires_at,
    )

    db.commit()

    return result


# ==================================================
# 3. VERIFY OTP AND CREATE ACCESS GRANT
# ==================================================


@router.post(
    "/otp/verify",
    response_model=PatientAccessGrantResponse,
)
def verify_access_otp(
    payload: PatientAccessOTPVerifyRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    validate_hospital(
        db,
        request,
        session,
        payload.hospital_id,
    )

    try:
        verification = verify_patient_access_otp(
            db,
            session=session,
            challenge_id=payload.challenge_id,
            otp=payload.otp,
            hospital_id=payload.hospital_id,
            access_reason=payload.access_reason,
        )

    except PatientAccessError:
        db.rollback()

        raise verification_failed()

    if verification is None:
        deny_patient_access(
            db,
            request,
            session,
            payload.hospital_id,
            method="otp",
        )

        raise verification_failed()

    patient = db.get(
        Patient,
        verification.patient_id,
    )

    try:
        grant = create_access_grant(
            db,
            session=session,
            patient=patient,
            hospital_id=payload.hospital_id,
            access_reason=payload.access_reason,
            verification_method="otp",
            otp_verification=verification,
        )

    except PatientAccessError:
        db.rollback()

        raise verification_failed()

    audit_event(
        db,
        request,
        session,
        action=AuditAction.OTP_VERIFIED,
        outcome="success",
        patient_id=patient.id,
        hospital_id=payload.hospital_id,
        metadata={
            "purpose": "patient_access",
            "verification_method": "otp",
        },
    )

    return complete_grant(
        db,
        request,
        response,
        session,
        grant,
    )


# ==================================================
# 4. LIST ACTIVE PATIENT ACCESS GRANTS
# ==================================================


@router.get(
    "/grants",
    response_model=list[PatientAccessGrantResponse],
)
def get_access_grants(
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
):
    response.headers["Cache-Control"] = "no-store"

    grants = list_active_access_grants(
        db,
        session,
    )

    return [
        build_grant_response(db, grant)
        for grant in grants
    ]


# ==================================================
# 5. GET A SPECIFIC ACTIVE ACCESS GRANT
# ==================================================


@router.get(
    "/grants/{grant_id}",
    response_model=PatientAccessGrantResponse,
)
def get_access_grant(
    response: Response,
    db: DatabaseSession,
    grant: AuthorizedPatientAccess,
):
    response.headers["Cache-Control"] = "no-store"

    return build_grant_response(
        db,
        grant,
    )
