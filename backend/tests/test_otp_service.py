
from datetime import timedelta

import pytest

from app.core.config import settings

from app.core.security import (
    generate_otp,
    hash_otp,
)

from app.database.mixins import utc_now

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

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


# ==========================================
# Shared fixtures
# ==========================================

@pytest.fixture
def patient(db_session):

    return create_patient(db_session)


@pytest.fixture
def doctor(db_session):

    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    return doctor


@pytest.fixture
def challenge(db_session, patient):

    return create_otp_challenge(
        db_session,
        purpose="patient_login",
        patient_id=patient.id,
    )


def wrong_otp(otp):

    replacement = (
        "2" if otp[0] == "1" else "1"
    )

    return replacement + otp[1:]


def verify(db, challenge, otp=None):

    return verify_and_consume_otp(
        db,
        challenge_id=(
            challenge.verification.challenge_id
        ),
        otp=challenge.otp if otp is None else otp,
        purpose="patient_login",
    )


def move_challenge_to_past(
    db,
    challenge,
    seconds,
):

    verification = challenge.verification

    verification.created_at -= timedelta(
        seconds=seconds
    )

    verification.expires_at -= timedelta(
        seconds=seconds
    )

    db.flush()


# ==========================================
# OTP creation tests (10)
# ==========================================

def test_create_patient_otp(
    challenge,
    patient,
):

    verification = challenge.verification

    assert verification.id is not None
    assert verification.patient_id == patient.id
    assert verification.doctor_id is None
    assert verification.purpose == "patient_login"


def test_create_doctor_otp(
    db_session,
    doctor,
):

    challenge = create_otp_challenge(
        db_session,
        purpose="doctor_login",
        doctor_id=doctor.id,
    )

    assert (
        challenge.verification.doctor_id
        == doctor.id
    )

    assert (
        challenge.verification.purpose
        == "doctor_login"
    )


def test_otp_length(challenge):

    assert len(challenge.otp) == (
        settings.OTP_LENGTH
    )


def test_otp_expiration_duration(challenge):

    verification = challenge.verification

    assert (
        verification.expires_at
        - verification.created_at
    ) == timedelta(
        minutes=settings.OTP_EXPIRY_MINUTES
    )


def test_otp_stores_hash(challenge):

    verification = challenge.verification

    assert verification.otp_hash == hash_otp(
        challenge.otp,
        verification.challenge_id,
        verification.purpose,
    )

    assert verification.otp_hash != challenge.otp


def test_otp_initial_attempt_count(challenge):

    assert challenge.verification.attempt_count == 0

    assert challenge.verification.max_attempts == (
        settings.OTP_MAX_ATTEMPTS
    )


def test_missing_patient_rejected(db_session):

    with pytest.raises(OTPIdentityError):

        create_otp_challenge(
            db_session,
            purpose="patient_login",
        )


def test_inactive_patient_rejected(
    db_session,
    patient,
):

    patient.is_active = False
    db_session.flush()

    with pytest.raises(OTPIdentityError):

        create_otp_challenge(
            db_session,
            purpose="patient_login",
            patient_id=patient.id,
        )


def test_unverified_doctor_rejected(
    db_session,
    doctor,
):

    doctor.is_verified = False
    db_session.flush()

    with pytest.raises(OTPIdentityError):

        create_otp_challenge(
            db_session,
            purpose="doctor_login",
            doctor_id=doctor.id,
        )


def test_unsupported_purpose_rejected(
    db_session,
    patient,
):

    with pytest.raises(OTPIdentityError):

        create_otp_challenge(
            db_session,
            purpose="patient_access",
            patient_id=patient.id,
        )


# ==========================================
# OTP cooldown tests (4)
# ==========================================

def test_immediate_resend_rejected(
    db_session,
    patient,
    challenge,
):

    with pytest.raises(OTPCooldownError) as error:

        create_otp_challenge(
            db_session,
            purpose="patient_login",
            patient_id=patient.id,
        )

    assert error.value.retry_after_seconds > 0


def test_resend_after_cooldown(
    db_session,
    patient,
    challenge,
):

    move_challenge_to_past(
        db_session,
        challenge,
        settings.OTP_RESEND_COOLDOWN_SECONDS + 1,
    )

    second = create_otp_challenge(
        db_session,
        purpose="patient_login",
        patient_id=patient.id,
    )

    assert (
        second.verification.challenge_id
        != challenge.verification.challenge_id
    )


def test_resend_invalidates_previous_otp(
    db_session,
    patient,
    challenge,
):

    move_challenge_to_past(
        db_session,
        challenge,
        settings.OTP_RESEND_COOLDOWN_SECONDS + 1,
    )

    create_otp_challenge(
        db_session,
        purpose="patient_login",
        patient_id=patient.id,
    )

    db_session.refresh(challenge.verification)

    assert (
        challenge.verification.invalidated_at
        is not None
    )


def test_cooldown_is_identity_specific(
    db_session,
    challenge,
):

    second_patient = create_patient(
        db_session,
        number=2,
    )

    second = create_otp_challenge(
        db_session,
        purpose="patient_login",
        patient_id=second_patient.id,
    )

    assert (
        second.verification.patient_id
        == second_patient.id
    )


# ==========================================
# OTP verification tests (10)
# ==========================================

def test_correct_otp(
    db_session,
    challenge,
):

    result = verify(db_session, challenge)

    assert result.success is True
    assert result.reason == "verified"


def test_correct_otp_sets_verified_at(
    db_session,
    challenge,
):

    verify(db_session, challenge)

    assert (
        challenge.verification.verified_at
        is not None
    )


def test_correct_otp_is_consumed(
    db_session,
    challenge,
):

    verify(db_session, challenge)

    assert (
        challenge.verification.consumed_at
        is not None
    )


def test_consumed_otp_cannot_be_reused(
    db_session,
    challenge,
):

    assert verify(
        db_session, challenge
    ).success

    second = verify(
        db_session, challenge
    )

    assert second.success is False
    assert second.reason == "already_consumed"


def test_incorrect_otp_rejected(
    db_session,
    challenge,
):

    result = verify(
        db_session,
        challenge,
        wrong_otp(challenge.otp),
    )

    assert result.success is False


def test_incorrect_otp_increments_attempts(
    db_session,
    challenge,
):

    verify(
        db_session,
        challenge,
        wrong_otp(challenge.otp),
    )

    assert (
        challenge.verification.attempt_count
        == 1
    )


def test_attempt_limit_invalidates_otp(
    db_session,
    challenge,
):

    for _ in range(settings.OTP_MAX_ATTEMPTS):

        result = verify(
            db_session,
            challenge,
            wrong_otp(challenge.otp),
        )

        assert result.success is False

    assert (
        challenge.verification.attempt_count
        == settings.OTP_MAX_ATTEMPTS
    )

    assert (
        challenge.verification.invalidated_at
        is not None
    )


def test_correct_otp_rejected_after_attempt_limit(
    db_session,
    challenge,
):

    for _ in range(settings.OTP_MAX_ATTEMPTS):

        verify(
            db_session,
            challenge,
            wrong_otp(challenge.otp),
        )

    assert not verify(
        db_session,
        challenge,
    ).success


def test_unknown_challenge_rejected(db_session):

    result = verify_and_consume_otp(
        db_session,
        challenge_id="f" * 32,
        otp=generate_otp(),
        purpose="patient_login",
    )

    assert result.success is False
    assert result.reason == "invalid_challenge"


def test_wrong_purpose_rejected(
    db_session,
    challenge,
):

    result = verify_and_consume_otp(
        db_session,
        challenge_id=(
            challenge.verification.challenge_id
        ),
        otp=challenge.otp,
        purpose="doctor_login",
    )

    assert result.success is False


# ==========================================
# OTP expiration and eligibility tests (3)
# ==========================================

def test_expired_otp_rejected(
    db_session,
    challenge,
):

    move_challenge_to_past(
        db_session,
        challenge,
        settings.OTP_EXPIRY_MINUTES * 60 + 1,
    )

    result = verify(
        db_session,
        challenge,
    )

    assert result.success is False
    assert result.reason == "expired"


def test_invalidated_otp_rejected(
    db_session,
    challenge,
):

    challenge.verification.invalidated_at = (
        utc_now()
    )

    db_session.flush()

    result = verify(
        db_session,
        challenge,
    )

    assert result.success is False
    assert result.reason == "invalidated"


def test_deactivated_patient_otp_rejected(
    db_session,
    patient,
    challenge,
):

    patient.is_active = False
    db_session.flush()

    result = verify(
        db_session,
        challenge,
    )

    assert result.success is False
    assert result.reason == "ineligible_identity"


# ==========================================
# OTP delivery tests (3)
# ==========================================

def test_development_otp_delivery(
    monkeypatch,
    capsys,
):

    monkeypatch.setattr(
        settings,
        "APP_ENV",
        "development",
    )

    monkeypatch.setattr(
        settings,
        "OTP_SIMULATION_ENABLED",
        True,
    )

    otp = generate_otp()

    deliver_otp(
        otp=otp,
        challenge_id="a" * 32,
    )

    captured = capsys.readouterr()

    assert "DEVELOPMENT OTP SIMULATION" in (
        captured.out
    )

    assert f"OTP: {otp}" in captured.out


def test_disabled_otp_simulation_rejected(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "OTP_SIMULATION_ENABLED",
        False,
    )

    with pytest.raises(OTPDeliveryError):

        deliver_otp(
            otp=generate_otp(),
            challenge_id="a" * 32,
        )


def test_production_otp_simulation_rejected(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "APP_ENV",
        "production",
    )

    monkeypatch.setattr(
        settings,
        "OTP_SIMULATION_ENABLED",
        True,
    )

    with pytest.raises(OTPDeliveryError):

        deliver_otp(
            otp=generate_otp(),
            challenge_id="a" * 32,
        )
