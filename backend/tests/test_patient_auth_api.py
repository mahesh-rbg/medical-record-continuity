
from datetime import timedelta

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import select

from app.main import app

from app.core.config import settings
from app.core.security import hash_token

from app.database.mixins import utc_now
from app.database.session import get_db

from app.models.audit_log import AuditLog
from app.models.session import Session
from app.models.otp_verification import OTPVerification

from app.services.otp_delivery import OTPDeliveryError

from tests.test_identity_models import (
    create_patient,
)


DOB_URL = "/api/auth/patient/login/dob"

OTP_REQUEST_URL = (
    "/api/auth/patient/otp/request"
)

OTP_VERIFY_URL = (
    "/api/auth/patient/otp/verify"
)


# ==========================================
# Shared fixtures
# ==========================================

@pytest.fixture
def client(db_session):

    def override_get_db():

        yield db_session

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    try:

        with TestClient(
            app,
            base_url="http://localhost",
        ) as test_client:

            yield test_client

    finally:

        app.dependency_overrides.pop(
            get_db,
            None,
        )


@pytest.fixture
def patient(db_session):

    return create_patient(db_session)


@pytest.fixture
def delivered_otps(monkeypatch):

    captured = {}

    def fake_delivery(
        *,
        otp,
        challenge_id,
    ):

        captured[challenge_id] = otp

    monkeypatch.setattr(
        "app.routers.patient_auth.deliver_otp",
        fake_delivery,
    )

    return captured


def dob_payload(patient):

    return {
        "dummy_aadhaar": patient.dummy_aadhaar,
        "date_of_birth": (
            patient.date_of_birth.isoformat()
        ),
    }


def request_otp(client, patient):

    return client.post(
        OTP_REQUEST_URL,
        json={
            "dummy_aadhaar": (
                patient.dummy_aadhaar
            ),
        },
    )


@pytest.fixture
def otp_challenge(
    client,
    patient,
    delivered_otps,
):

    response = request_otp(
        client,
        patient,
    )

    assert response.status_code == 202

    challenge_id = response.json()[
        "challenge_id"
    ]

    return {
        "challenge_id": challenge_id,
        "otp": delivered_otps[challenge_id],
    }


def wrong_otp(otp):

    replacement = (
        "2" if otp[0] == "1" else "1"
    )

    return replacement + otp[1:]


def get_otp_record(db, challenge_id):

    db.expire_all()

    return db.scalar(
        select(OTPVerification).where(
            OTPVerification.challenge_id
            == challenge_id
        )
    )


# ==========================================
# DOB authentication tests (10)
# ==========================================

def test_correct_dob_login(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.json()["role"] == "patient"


def test_dob_login_returns_patient_identity(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    identity = response.json()["patient"]

    assert identity["patient_code"] == (
        patient.patient_code
    )

    assert identity["full_name"] == (
        patient.full_name
    )


def test_incorrect_dob_rejected(
    client,
    patient,
):

    payload = dob_payload(patient)

    payload["date_of_birth"] = "1990-01-01"

    response = client.post(
        DOB_URL,
        json=payload,
    )

    assert response.status_code == 401


def test_unknown_patient_rejected(client):

    response = client.post(
        DOB_URL,
        json={
            "dummy_aadhaar": "000099999999",
            "date_of_birth": "2000-01-15",
        },
    )

    assert response.status_code == 401


def test_inactive_patient_rejected(
    client,
    db_session,
    patient,
):

    patient.is_active = False
    db_session.flush()

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 401


def test_dob_authentication_disabled(
    client,
    patient,
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "ALLOW_DOB_AUTHENTICATION",
        False,
    )

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 403


def test_invalid_aadhaar_format(client):

    response = client.post(
        DOB_URL,
        json={
            "dummy_aadhaar": "123",
            "date_of_birth": "2000-01-15",
        },
    )

    assert response.status_code == 422


def test_missing_dob_rejected(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json={
            "dummy_aadhaar": (
                patient.dummy_aadhaar
            ),
        },
    )

    assert response.status_code == 422


def test_non_demo_identifier_rejected(
    client,
    db_session,
):

    patient = create_patient(
        db_session,
        number=2,
        aadhaar="999999999999",
    )

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 401


def test_failed_login_does_not_set_cookies(
    client,
    patient,
):

    payload = dob_payload(patient)

    payload["date_of_birth"] = "1990-01-01"

    response = client.post(
        DOB_URL,
        json=payload,
    )

    assert settings.SESSION_COOKIE_NAME not in (
        response.cookies
    )


# ==========================================
# Session and cookie tests (5)
# ==========================================

def test_login_creates_session(
    client,
    db_session,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 200

    session = db_session.scalar(
        select(Session).where(
            Session.patient_id == patient.id
        )
    )

    assert session is not None
    assert session.role == "patient"


def test_session_cookie_is_httponly(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    cookies = response.headers.get_list(
        "set-cookie"
    )

    session_cookie = next(
        value
        for value in cookies
        if value.startswith(
            settings.SESSION_COOKIE_NAME + "="
        )
    )

    assert "httponly" in session_cookie.lower()


def test_csrf_cookie_is_readable(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    cookies = response.headers.get_list(
        "set-cookie"
    )

    csrf_cookie = next(
        value
        for value in cookies
        if value.startswith(
            settings.CSRF_COOKIE_NAME + "="
        )
    )

    assert "httponly" not in csrf_cookie.lower()


def test_session_token_stored_as_hash(
    client,
    db_session,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    raw_token = response.cookies.get(
        settings.SESSION_COOKIE_NAME
    )

    session = db_session.scalar(
        select(Session).where(
            Session.patient_id == patient.id
        )
    )

    assert session.token_hash == hash_token(
        raw_token
    )

    assert session.token_hash != raw_token


def test_response_does_not_expose_session_token(
    client,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    raw_token = response.cookies.get(
        settings.SESSION_COOKIE_NAME
    )

    assert raw_token not in response.text

    assert response.headers[
        "cache-control"
    ] == "no-store"


# ==========================================
# OTP request tests (6)
# ==========================================

def test_request_patient_otp(
    client,
    patient,
    delivered_otps,
):

    response = request_otp(
        client,
        patient,
    )

    assert response.status_code == 202

    challenge_id = response.json()[
        "challenge_id"
    ]

    assert challenge_id in delivered_otps


def test_otp_not_exposed_in_response(
    client,
    patient,
    delivered_otps,
):

    response = request_otp(
        client,
        patient,
    )

    data = response.json()

    assert "otp" not in data
    assert "otp_hash" not in data

    assert set(data) == {
        "challenge_id",
        "expires_at",
        "expires_in_seconds",
        "resend_after_seconds",
        "message",
    }


def test_unknown_patient_otp_request(
    client,
    delivered_otps,
):

    response = client.post(
        OTP_REQUEST_URL,
        json={
            "dummy_aadhaar": "000099999999",
        },
    )

    assert response.status_code == 202
    assert delivered_otps == {}


def test_otp_resend_cooldown(
    client,
    patient,
    delivered_otps,
):

    first = request_otp(client, patient)
    second = request_otp(client, patient)

    assert first.status_code == 202
    assert second.status_code == 202

    assert len(delivered_otps) == 1


def test_inactive_patient_otp_not_delivered(
    client,
    db_session,
    patient,
    delivered_otps,
):

    patient.is_active = False
    db_session.flush()

    response = request_otp(
        client,
        patient,
    )

    assert response.status_code == 202
    assert delivered_otps == {}


def test_delivery_failure_invalidates_otp(
    client,
    db_session,
    patient,
    monkeypatch,
):

    def failed_delivery(**kwargs):

        raise OTPDeliveryError(
            "Simulated delivery failure."
        )

    monkeypatch.setattr(
        "app.routers.patient_auth.deliver_otp",
        failed_delivery,
    )

    response = request_otp(
        client,
        patient,
    )

    assert response.status_code == 202

    record = db_session.scalar(
        select(OTPVerification).where(
            OTPVerification.patient_id
            == patient.id
        )
    )

    assert record.invalidated_at is not None


# ==========================================
# OTP verification tests (6)
# ==========================================

def test_correct_otp_login(
    client,
    otp_challenge,
):

    response = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    assert response.status_code == 200
    assert response.json()["role"] == "patient"

    assert settings.SESSION_COOKIE_NAME in (
        response.cookies
    )


def test_incorrect_otp_attempt_persisted(
    client,
    db_session,
    otp_challenge,
):

    payload = {
        **otp_challenge,
        "otp": wrong_otp(
            otp_challenge["otp"]
        ),
    }

    response = client.post(
        OTP_VERIFY_URL,
        json=payload,
    )

    assert response.status_code == 401

    record = get_otp_record(
        db_session,
        otp_challenge["challenge_id"],
    )

    assert record.attempt_count == 1


def test_otp_reuse_rejected(
    client,
    otp_challenge,
):

    first = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    second = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    assert first.status_code == 200
    assert second.status_code == 401


def test_expired_otp_rejected(
    client,
    db_session,
    otp_challenge,
):

    record = get_otp_record(
        db_session,
        otp_challenge["challenge_id"],
    )

    record.created_at = (
        utc_now() - timedelta(minutes=10)
    )

    record.expires_at = (
        utc_now() - timedelta(minutes=5)
    )

    db_session.flush()

    response = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    assert response.status_code == 401


def test_otp_attempt_limit_enforced(
    client,
    otp_challenge,
):

    payload = {
        **otp_challenge,
        "otp": wrong_otp(
            otp_challenge["otp"]
        ),
    }

    for _ in range(
        settings.OTP_MAX_ATTEMPTS
    ):

        response = client.post(
            OTP_VERIFY_URL,
            json=payload,
        )

        assert response.status_code == 401

    response = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    assert response.status_code == 401


def test_unknown_otp_challenge_rejected(client):

    response = client.post(
        OTP_VERIFY_URL,
        json={
            "challenge_id": "f" * 32,
            "otp": "123456",
        },
    )

    assert response.status_code == 401


# ==========================================
# Audit integration tests (3)
# ==========================================

def test_successful_login_audited(
    client,
    db_session,
    patient,
):

    response = client.post(
        DOB_URL,
        json=dob_payload(patient),
    )

    assert response.status_code == 200

    logs = db_session.scalars(
        select(AuditLog).where(
            AuditLog.actor_patient_id
            == patient.id
        )
    ).all()

    actions = {
        log.action for log in logs
    }

    assert "patient_login" in actions
    assert "session_created" in actions


def test_failed_login_audited(
    client,
    db_session,
    patient,
):

    payload = dob_payload(patient)

    payload["date_of_birth"] = "1990-01-01"

    response = client.post(
        DOB_URL,
        json=payload,
    )

    assert response.status_code == 401

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "patient_login",
            AuditLog.outcome == "failure",
        )
    )

    assert log is not None
    assert log.actor_type == "anonymous"


def test_successful_otp_verification_audited(
    client,
    db_session,
    otp_challenge,
):

    response = client.post(
        OTP_VERIFY_URL,
        json=otp_challenge,
    )

    assert response.status_code == 200

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "otp_verified",
            AuditLog.outcome == "success",
        )
    )

    assert log is not None

    assert log.event_metadata[
        "verification_method"
    ] == "otp"
