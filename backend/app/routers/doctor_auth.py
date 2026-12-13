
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

from app.models.doctor import Doctor

from app.schemas.auth import (
    DoctorOTPRequest,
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
    complete_doctor_authentication,
)

from app.services.session_service import (
    is_doctor_eligible,
    InvalidIdentityError,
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
    prefix="/api/auth/doctor",
    tags=["Doctor Authentication"],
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
        message=(
            "If the account is eligible, "
            "an OTP will be issued."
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
# Request doctor login OTP
# ==========================================

@router.post(
    "/otp/request",
    response_model=OTPChallengeResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_doctor_otp(
    payload: DoctorOTPRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
):

    response.headers["Cache-Control"] = "no-store"

    doctor = db.scalar(
        select(Doctor).where(
            Doctor.doctor_code == payload.doctor_code
        )
    )

    if doctor is None:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="ineligible_identity",
            purpose="doctor_login",
        )

        db.commit()

        return build_dummy_challenge_response()

    try:

        challenge = create_otp_challenge(
            db,
            purpose="doctor_login",
            doctor_id=doctor.id,
        )

    except OTPCooldownError:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="cooldown",
            purpose="doctor_login",
        )

        db.commit()

        return build_dummy_challenge_response()

    except OTPIdentityError:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_REQUESTED,
            reason_code="ineligible_identity",
            purpose="doctor_login",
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
            purpose="doctor_login",
        )

        db.commit()

        return build_dummy_challenge_response()

    create_audit_log(
        db,
        actor_type="anonymous",
        action=AuditAction.OTP_REQUESTED,
        outcome="success",
        resource_type="otp_verification",
        resource_id=verification.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "purpose": "doctor_login",
            "simulation": (
                settings.OTP_SIMULATION_ENABLED
            ),
        },
    )

    db.commit()

    return result


# ==========================================
# Verify doctor login OTP
# ==========================================

@router.post(
    "/otp/verify",
    response_model=AuthenticationResponse,
)
def verify_doctor_otp(
    payload: OTPVerificationRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
):

    result = verify_and_consume_otp(
        db,
        challenge_id=payload.challenge_id,
        otp=payload.otp,
        purpose="doctor_login",
    )

    if not result.success:

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_VERIFIED,
            reason_code=result.reason,
            purpose="doctor_login",
        )

        db.commit()

        raise authentication_error()

    verification = result.verification

    if verification is None:

        db.rollback()

        raise authentication_error()

    doctor = db.get(
        Doctor,
        verification.doctor_id,
    )

    if (
        doctor is None
        or not is_doctor_eligible(db, doctor.id)
    ):

        record_auth_failure(
            db,
            request,
            action=AuditAction.OTP_VERIFIED,
            reason_code="ineligible_identity",
            purpose="doctor_login",
        )

        db.commit()

        raise authentication_error()

    create_audit_log(
        db,
        actor_type="doctor",
        actor_doctor_id=doctor.id,
        action=AuditAction.OTP_VERIFIED,
        outcome="success",
        resource_type="otp_verification",
        resource_id=verification.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        event_metadata={
            "purpose": "doctor_login",
            "verification_method": "otp",
        },
    )

    try:

        return complete_doctor_authentication(
            db,
            request,
            response,
            doctor=doctor,
        )

    except InvalidIdentityError:

        # Roll back incomplete authentication,
        # including session creation and success logs.

        db.rollback()

        record_auth_failure(
            db,
            request,
            action=AuditAction.DOCTOR_LOGIN,
            reason_code="ineligible_identity",
            purpose="doctor_login",
        )

        db.commit()

        raise authentication_error()
