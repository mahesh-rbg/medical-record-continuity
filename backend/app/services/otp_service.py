
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal

from sqlalchemy import select, update
from sqlalchemy.orm import Session as DBSession

from app.core.config import settings

from app.core.security import (
    generate_otp,
    generate_challenge_id,
    hash_otp,
    verify_otp,
)

from app.database.mixins import utc_now

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.otp_verification import OTPVerification

from app.services.session_service import (
    is_patient_eligible,
    is_doctor_eligible,
)


LoginPurpose = Literal[
    "patient_login",
    "doctor_login",
]


# ==========================================
# OTP exceptions
# ==========================================

class OTPServiceError(Exception):
    pass


class OTPIdentityError(OTPServiceError):
    pass


class OTPCooldownError(OTPServiceError):

    def __init__(self, retry_after_seconds: int):

        self.retry_after_seconds = retry_after_seconds

        super().__init__(
            "Please wait before requesting another OTP."
        )


# ==========================================
# OTP service results
# ==========================================

@dataclass(frozen=True, slots=True)
class OTPChallenge:

    verification: OTPVerification

    otp: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class OTPVerificationResult:

    success: bool

    reason: str

    verification: OTPVerification | None = None


# ==========================================
# Validate and lock login identity
# ==========================================

def lock_login_identity(
    db: DBSession,
    *,
    purpose: LoginPurpose,
    patient_id: int | None,
    doctor_id: int | None,
) -> None:

    if purpose == "patient_login":

        if patient_id is None or doctor_id is not None:
            raise OTPIdentityError(
                "Invalid patient identity."
            )

        patient = db.scalar(
            select(Patient)
            .where(Patient.id == patient_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if (
            patient is None
            or not is_patient_eligible(db, patient_id)
        ):
            raise OTPIdentityError(
                "Patient is not eligible."
            )

    elif purpose == "doctor_login":

        if doctor_id is None or patient_id is not None:
            raise OTPIdentityError(
                "Invalid doctor identity."
            )

        doctor = db.scalar(
            select(Doctor)
            .where(Doctor.id == doctor_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if (
            doctor is None
            or not is_doctor_eligible(db, doctor_id)
        ):
            raise OTPIdentityError(
                "Doctor is not eligible."
            )

    else:
        raise OTPIdentityError(
            "Unsupported OTP purpose."
        )


# ==========================================
# OTP challenge creation
# ==========================================

def create_otp_challenge(
    db: DBSession,
    *,
    purpose: LoginPurpose,
    patient_id: int | None = None,
    doctor_id: int | None = None,
) -> OTPChallenge:

    lock_login_identity(
        db,
        purpose=purpose,
        patient_id=patient_id,
        doctor_id=doctor_id,
    )

    now = utc_now()

    identity_filters = (
        OTPVerification.purpose == purpose,
        OTPVerification.patient_id == patient_id,
        OTPVerification.doctor_id == doctor_id,
        OTPVerification.session_id.is_(None),
    )

    latest = db.scalar(
        select(OTPVerification)
        .where(*identity_filters)
        .order_by(
            OTPVerification.created_at.desc(),
            OTPVerification.id.desc(),
        )
        .limit(1)
        .with_for_update()
    )

    # Enforce resend cooldown.

    if latest is not None:

        elapsed = (
            now - latest.created_at
        ).total_seconds()

        cooldown = (
            settings.OTP_RESEND_COOLDOWN_SECONDS
        )

        if elapsed < cooldown:

            remaining = max(
                1,
                int(cooldown - elapsed + 0.999),
            )

            raise OTPCooldownError(remaining)

    # Invalidate previous unused challenges.

    db.execute(
        update(OTPVerification)
        .where(
            *identity_filters,
            OTPVerification.consumed_at.is_(None),
            OTPVerification.invalidated_at.is_(None),
        )
        .values(invalidated_at=now)
    )

    otp = generate_otp()

    challenge_id = generate_challenge_id()

    verification = OTPVerification(
        challenge_id=challenge_id,
        purpose=purpose,
        patient_id=patient_id,
        doctor_id=doctor_id,
        session_id=None,
        otp_hash=hash_otp(
            otp,
            challenge_id,
            purpose,
        ),
        attempt_count=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        created_at=now,
        expires_at=now + timedelta(
            minutes=settings.OTP_EXPIRY_MINUTES
        ),
    )

    db.add(verification)
    db.flush()

    return OTPChallenge(
        verification=verification,
        otp=otp,
    )


# ==========================================
# OTP verification and consumption
# ==========================================

def verify_and_consume_otp(
    db: DBSession,
    *,
    challenge_id: str,
    otp: str,
    purpose: LoginPurpose,
) -> OTPVerificationResult:

    if purpose not in (
        "patient_login",
        "doctor_login",
    ):
        return OTPVerificationResult(
            False,
            "invalid_purpose",
        )

    # Read challenge to identify its owner.

    candidate = db.scalar(
        select(OTPVerification).where(
            OTPVerification.challenge_id == challenge_id,
            OTPVerification.purpose == purpose,
        )
    )

    if candidate is None:
        return OTPVerificationResult(
            False,
            "invalid_challenge",
        )

    # Lock identity before locking challenge.
    # Use the same lock order as challenge creation.

    try:

        lock_login_identity(
            db,
            purpose=purpose,
            patient_id=candidate.patient_id,
            doctor_id=candidate.doctor_id,
        )

    except OTPIdentityError:

        return OTPVerificationResult(
            False,
            "ineligible_identity",
        )

    verification = db.scalar(
        select(OTPVerification)
        .where(
            OTPVerification.challenge_id == challenge_id,
            OTPVerification.purpose == purpose,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if verification is None:
        return OTPVerificationResult(
            False,
            "invalid_challenge",
        )

    now = utc_now()

    if verification.consumed_at is not None:
        return OTPVerificationResult(
            False,
            "already_consumed",
        )

    if verification.invalidated_at is not None:
        return OTPVerificationResult(
            False,
            "invalidated",
        )

    if verification.expires_at <= now:

        verification.invalidated_at = now

        db.flush()

        return OTPVerificationResult(
            False,
            "expired",
        )

    if (
        verification.attempt_count
        >= verification.max_attempts
    ):

        verification.invalidated_at = now

        db.flush()

        return OTPVerificationResult(
            False,
            "attempt_limit",
        )

    # Check submitted OTP.

    correct = verify_otp(
        otp=otp,
        challenge_id=challenge_id,
        purpose=purpose,
        expected_hash=verification.otp_hash,
    )

    if not correct:

        verification.attempt_count += 1

        if (
            verification.attempt_count
            >= verification.max_attempts
        ):

            verification.invalidated_at = now

            db.flush()

            return OTPVerificationResult(
                False,
                "attempt_limit",
            )

        db.flush()

        return OTPVerificationResult(
            False,
            "incorrect_otp",
        )

    # Verify and consume in the same transaction.

    verification.verified_at = now
    verification.consumed_at = now

    db.flush()

    return OTPVerificationResult(
        True,
        "verified",
        verification,
    )
