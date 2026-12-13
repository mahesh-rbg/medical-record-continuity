
from datetime import date, datetime, timedelta, timezone

import pytest

from pydantic import ValidationError

from app.core.config import settings

from app.schemas.auth import (
    PatientDOBLoginRequest,
    PatientOTPRequest,
    DoctorOTPRequest,
    OTPVerificationRequest,
    PatientAccessDOBRequest,
    PatientAccessOTPRequest,
    PatientAccessOTPVerifyRequest,
    OTPChallengeResponse,
    PatientIdentityResponse,
    DoctorIdentityResponse,
    HospitalAffiliationResponse,
    AuthenticationResponse,
    SessionStatusResponse,
    PatientAccessGrantResponse,
    MessageResponse,
)


# ==========================================
# Shared fictional test values
# ==========================================

AADHAAR = "000000000001"
DOB = date(2000, 1, 15)
CHALLENGE_ID = "a" * 32
OTP = "1" * settings.OTP_LENGTH


def future_expiry():

    return datetime.now(timezone.utc) + timedelta(
        minutes=30
    )


def patient_identity():

    return PatientIdentityResponse(
        patient_code="TESTPAT000001",
        full_name="Fictional Patient",
    )


def doctor_identity():

    return DoctorIdentityResponse(
        doctor_code="TESTDOC000001",
        full_name="Fictional Doctor",
        specialization="General Medicine",
        is_verified=True,
    )


# ==========================================
# Patient authentication tests (10)
# ==========================================

def test_valid_patient_dob_login():

    request = PatientDOBLoginRequest(
        dummy_aadhaar=AADHAAR,
        date_of_birth=DOB,
    )

    assert request.dummy_aadhaar == AADHAAR
    assert request.date_of_birth == DOB


@pytest.mark.parametrize(
    "invalid_aadhaar",
    [
        "",
        "12345",
        "1234567890123",
        "ABCDEFGHIJKL",
        123456789012,
    ],
)
def test_invalid_aadhaar(invalid_aadhaar):

    with pytest.raises(ValidationError):

        PatientOTPRequest(
            dummy_aadhaar=invalid_aadhaar
        )


def test_future_date_of_birth_rejected():

    with pytest.raises(ValidationError):

        PatientDOBLoginRequest(
            dummy_aadhaar=AADHAAR,
            date_of_birth=date.today() + timedelta(days=1),
        )


def test_invalid_date_of_birth_rejected():

    with pytest.raises(ValidationError):

        PatientDOBLoginRequest(
            dummy_aadhaar=AADHAAR,
            date_of_birth="not-a-date",
        )


def test_patient_otp_request():

    request = PatientOTPRequest(
        dummy_aadhaar=AADHAAR
    )

    assert request.dummy_aadhaar == AADHAAR


def test_extra_patient_fields_rejected():

    with pytest.raises(ValidationError):

        PatientOTPRequest(
            dummy_aadhaar=AADHAAR,
            role="doctor",
        )


# ==========================================
# Doctor authentication tests (4)
# ==========================================

def test_valid_doctor_code():

    request = DoctorOTPRequest(
        doctor_code="DOC000001"
    )

    assert request.doctor_code == "DOC000001"


def test_doctor_code_normalization():

    request = DoctorOTPRequest(
        doctor_code="  doc000001  "
    )

    assert request.doctor_code == "DOC000001"


@pytest.mark.parametrize(
    "invalid_code",
    [
        "",
        "DOC@123",
    ],
)
def test_invalid_doctor_code(invalid_code):

    with pytest.raises(ValidationError):

        DoctorOTPRequest(
            doctor_code=invalid_code
        )


# ==========================================
# OTP verification tests (7)
# ==========================================

def test_valid_otp_verification_request():

    request = OTPVerificationRequest(
        challenge_id=CHALLENGE_ID,
        otp=OTP,
    )

    assert request.otp == OTP


def test_otp_preserves_leading_zeroes():

    otp = "0" * (settings.OTP_LENGTH - 1) + "1"

    request = OTPVerificationRequest(
        challenge_id=CHALLENGE_ID,
        otp=otp,
    )

    assert request.otp == otp


@pytest.mark.parametrize(
    "invalid_otp",
    [
        "123",
        "a" * settings.OTP_LENGTH,
        "１" * settings.OTP_LENGTH,
        123456,
    ],
)
def test_invalid_otp(invalid_otp):

    with pytest.raises(ValidationError):

        OTPVerificationRequest(
            challenge_id=CHALLENGE_ID,
            otp=invalid_otp,
        )


def test_invalid_challenge_id():

    with pytest.raises(ValidationError):

        OTPVerificationRequest(
            challenge_id="invalid-challenge",
            otp=OTP,
        )


# ==========================================
# Patient access request tests (7)
# ==========================================

def test_valid_patient_access_dob_request():

    request = PatientAccessDOBRequest(
        dummy_aadhaar=AADHAAR,
        date_of_birth=DOB,
        hospital_id=1,
        access_reason="Follow-up consultation",
    )

    assert request.hospital_id == 1


def test_valid_patient_access_otp_request():

    request = PatientAccessOTPRequest(
        dummy_aadhaar=AADHAAR,
        hospital_id=1,
        access_reason="Clinical consultation",
    )

    assert request.dummy_aadhaar == AADHAAR


def test_valid_patient_access_otp_verification():

    request = PatientAccessOTPVerifyRequest(
        challenge_id=CHALLENGE_ID,
        otp=OTP,
        hospital_id=1,
        access_reason="Medical record review",
    )

    assert request.otp == OTP


@pytest.mark.parametrize(
    "invalid_hospital_id",
    [0, -1],
)
def test_invalid_hospital_id(invalid_hospital_id):

    with pytest.raises(ValidationError):

        PatientAccessOTPRequest(
            dummy_aadhaar=AADHAAR,
            hospital_id=invalid_hospital_id,
            access_reason="Clinical consultation",
        )


def test_blank_access_reason_rejected():

    with pytest.raises(ValidationError):

        PatientAccessOTPRequest(
            dummy_aadhaar=AADHAAR,
            hospital_id=1,
            access_reason="     ",
        )


def test_access_reason_length_limit():

    with pytest.raises(ValidationError):

        PatientAccessOTPRequest(
            dummy_aadhaar=AADHAAR,
            hospital_id=1,
            access_reason="a" * 501,
        )


# ==========================================
# Authentication response tests (5)
# ==========================================

def test_patient_authentication_response():

    response = AuthenticationResponse(
        role="patient",
        expires_at=future_expiry(),
        patient=patient_identity(),
    )

    assert response.authenticated is True
    assert response.doctor is None


def test_doctor_authentication_response():

    response = AuthenticationResponse(
        role="doctor",
        expires_at=future_expiry(),
        doctor=doctor_identity(),
        hospitals=[
            HospitalAffiliationResponse(
                hospital_id=1,
                hospital_code="TESTHOS000001",
                hospital_name="Fictional Hospital",
            )
        ],
    )

    assert response.role == "doctor"
    assert len(response.hospitals) == 1


def test_missing_patient_identity_rejected():

    with pytest.raises(ValidationError):

        AuthenticationResponse(
            role="patient",
            expires_at=future_expiry(),
        )


def test_mismatched_role_identity_rejected():

    with pytest.raises(ValidationError):

        AuthenticationResponse(
            role="doctor",
            expires_at=future_expiry(),
            patient=patient_identity(),
        )


def test_authentication_response_excludes_secrets():

    response = AuthenticationResponse(
        role="patient",
        expires_at=future_expiry(),
        patient=patient_identity(),
    )

    data = response.model_dump(mode="json")

    for field in (
        "token",
        "token_hash",
        "csrf_token_hash",
        "otp_hash",
        "otp_secret_key",
        "db_password",
    ):
        assert field not in data


# ==========================================
# Session status response tests (4)
# ==========================================

def test_unauthenticated_session_response():

    response = SessionStatusResponse(
        authenticated=False
    )

    assert response.model_dump(
        exclude_none=True
    ) == {"authenticated": False}


def test_authenticated_patient_session():

    response = SessionStatusResponse(
        authenticated=True,
        role="patient",
        expires_at=future_expiry(),
        patient=patient_identity(),
    )

    assert response.authenticated is True


def test_unauthenticated_identity_rejected():

    with pytest.raises(ValidationError):

        SessionStatusResponse(
            authenticated=False,
            role="patient",
            patient=patient_identity(),
        )


def test_authenticated_session_requires_expiry():

    with pytest.raises(ValidationError):

        SessionStatusResponse(
            authenticated=True,
            role="patient",
            patient=patient_identity(),
        )


# ==========================================
# Other response tests (3)
# ==========================================

def test_otp_challenge_response():

    response = OTPChallengeResponse(
        challenge_id=CHALLENGE_ID,
        expires_at=future_expiry(),
        expires_in_seconds=300,
        resend_after_seconds=60,
    )

    data = response.model_dump()

    assert data["expires_in_seconds"] == 300
    assert "otp" not in data
    assert "otp_hash" not in data


def test_patient_access_grant_response():

    response = PatientAccessGrantResponse(
        grant_id=1,
        patient=patient_identity(),
        hospital_id=1,
        verification_method="dob",
        access_reason="Clinical consultation",
        expires_at=future_expiry(),
    )

    assert response.grant_id == 1
    assert response.verification_method == "dob"


def test_general_message_response():

    response = MessageResponse(
        message="Logout successful."
    )

    assert response.model_dump() == {
        "message": "Logout successful."
    }
