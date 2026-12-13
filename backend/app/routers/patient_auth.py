
from datetime import timedelta
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.core.config import settings
from app.core.security import generate_challenge_id

from app.database.mixins import utc_now
from app.database.session import get_db

from app.models.patient import Patient

from app.schemas.auth import (
    PatientDOBLoginRequest,
    PatientOTPRequest,
    OTPVerificationRequest,
    OTPChallengeResponse,
    AuthenticationResponse,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
    record_auth_failure,
    complete_patient_authentication,
)

from app.services.otp_service import (
    OTPIdentityError,
    OTPCooldownError,
    create_otp_challenge,
    verify_and_consume_otp,
)

from app.services.otp_delivery import (
    OTPDeliveryError,
    deliver_otp,
)


router = APIRouter(
    prefix="/api/auth/patient",
    tags=["Patient Authentication"],
)

DatabaseSession = Annotated[
    DBSession,
    Depends(get_db),
]


# ==========================================
# Generic authentication error
# ==========================================

def authentication_error():

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials.",
        headers={
            "Cache-Control": "no-store",
        },
    )


# ==========================================
# Find fictional patient
# ==========================================

def find_demo_patient(
    db: DBSession,
    dummy_aadhaar: str,
) -> Patient | None:

    # Restrict authentication to the reserved
    # fictional identifier format.

    if not dummy_aadhaar.startswith("0000"):
        return None

    return db.scalar(
        select(Patient).where(
            Patient.dummy_aadhaar == dummy_aadhaar,
            Patient.is_active.is_(True),
        )
    )


# ==========================================
# Generic OTP challenge response
# ==========================================

def build_challenge_response(
    challenge_id: str,
    expires_at,
) -> OTPChallengeResponse:

    return OTPChallengeResponse(
        challenge_id=challenge_id,
        expires_at=expires_at,
        expires_in_seconds=(
            settings.OTP_EXPIRY_MINUTES * 60
        ),
        resend_after_seconds=(
            settings.OTP_RESEND_COOLDOWN_SECONDS
        ),
    )


def build_dummy_challenge_response():

    return build_challenge_response(
        generate_challenge_id(),
        utc_now() + timedelta(
            minutes=settings.OTP_EXPIRY_MINUTES
        ),
    )


# ==========================================
# Patient login using DOB
# ==========================================

@router.post(
    "/login/dob",
    response_model=AuthenticationResponse,
)
def login_with_dob(
    payload: PatientDOBLoginRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
):

    if not settings.ALLOW_DOB_AUTHENTICATION:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="DOB authentication is disabled.",
        )

    patient = find_demo_patient(
        db,
        payload.dummy_aadhaar,
    )

    if (
        patient is None
        or patient.date_of_birth
        != payload.date_of_birth
    ):

        record_auth_failure(
            db,
            request,
            action=AuditAction.PATIENT_LOGIN,
            reason_code="invalid_credentials",
            target_patient_id=(
                patient.id
                if patient is not None
                else None
            ),
        )

        db.commit()

        raise authentication_error()

    return complete_patient_authentication(
        db,
        request,
        response,
        patient=patient,
        verification_method="dob",
    )


# ==========================================
# Request patient login OTP
# ==========================================

@router.post(
    "/otp/request",
    response_model=OTPChallengeResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_patient_otp(
    payload: PatientOTPRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
):

    response.headers["Cache-Control"] = "no-store"

    patient = find_demo_patient(
        db,
        payload.dummy_aadhaar,
    )

    if patient is None:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="ineligible_identity",
        )

        db.commit()

        return build_dummy_challenge_response()

    try:

        challenge = create_otp_challenge(
            db,
            purpose="patient_login",
            patient_id=patient.id,
        )

    except OTPCooldownError:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="cooldown",
            target_patient_id=patient.id,
        )

        db.commit()

        return build_dummy_challenge_response()

    except OTPIdentityError:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="ineligible_identity",
        )

        db.commit()

        return build_dummy_challenge_response()

    verification = challenge.verification

    result = build_challenge_response(
        verification.challenge_id,
        verification.expires_at,
    )

    try:

        deliver_otp(
            otp=challenge.otp,
            challenge_id=verification.challenge_id,
        )

    except OTPDeliveryError:

        verification.invalidated_at = utc_now()

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="delivery_failed",
            target_patient_id=patient.id,
        )

        db.commit()

        return build_dummy_challenge_response()

    create_audit_log(
        db,
        actor_type="anonymous",
        target_patient_id=patient.id,
        action=AuditAction.OTP_REQUESTED,
        outcome="success",
        resource_type="otp_verification",
        resource_id=verification.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "purpose": "patient_login",
            "simulation": (
                settings.OTP_SIMULATION_ENABLED
            ),
        },
    )

    db.commit()

    return result


# ==========================================
# Verify patient login OTP
# ==========================================

@router.post(
    "/otp/verify",
    response_model=AuthenticationResponse,
)
def verify_patient_otp(
    payload: OTPVerificationRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
):

    result = verify_and_consume_otp(
        db,
        challenge_id=payload.challenge_id,
        otp=payload.otp,
        purpose="patient_login",
    )

    if not result.success:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_VERIFIED,
            reason_code=result.reason,
        )

        # Persist failed OTP attempts and audit
        # events before returning an HTTP error.

        db.commit()

        raise authentication_error()

    verification = result.verification

    if verification is None:

        db.rollback()

        raise authentication_error()

    patient = db.get(
        Patient,
        verification.patient_id,
    )

    if (
        patient is None
        or not patient.is_active
        or not patient.dummy_aadhaar.startswith("0000")
    ):

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_VERIFIED,
            reason_code="ineligible_identity",
        )

        db.commit()

        raise authentication_error()

    create_audit_log(
        db,
        actor_type="patient",
        actor_patient_id=patient.id,
        target_patient_id=patient.id,
        action=AuditAction.OTP_VERIFIED,
        outcome="success",
        resource_type="otp_verification",
        resource_id=verification.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "purpose": "patient_login",
            "verification_method": "otp",
        },
    )

    return complete_patient_authentication(
        db,
        request,
        response,
        patient=patient,
        verification_method="otp",
    )
