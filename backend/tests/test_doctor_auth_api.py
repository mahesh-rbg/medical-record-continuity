
from datetime import timedelta

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import select, func

from app.main import app

from app.core.config import settings
from app.core.security import hash_token

from app.database.mixins import utc_now
from app.database.session import get_db

from app.models.session import Session
from app.models.otp_verification import OTPVerification
from app.models.audit_log import AuditLog
from app.models.patient_access_grant import PatientAccessGrant

from app.services.otp_delivery import OTPDeliveryError

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


# ==========================================
# API endpoints
# ==========================================

DOCTOR_OTP_REQUEST_URL = (
    "/api/auth/doctor/otp/request"
)

DOCTOR_OTP_VERIFY_URL = (
    "/api/auth/doctor/otp/verify"
)

PATIENT_OTP_REQUEST_URL = (
    "/api/auth/patient/otp/request"
)

PATIENT_OTP_VERIFY_URL = (
    "/api/auth/patient/otp/verify"
)

PATIENT_DOB_URL = (
    "/api/auth/patient/login/dob"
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
def doctor_context(db_session):

    doctor = create_doctor(db_session)

    hospital = create_hospital(db_session)

    affiliation = create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    return {
        "doctor": doctor,
        "hospital": hospital,
        "affiliation": affiliation,
    }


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
        "app.routers.doctor_auth.deliver_otp",
        fake_delivery,
    )

    monkeypatch.setattr(
        "app.routers.patient_auth.deliver_otp",
        fake_delivery,
    )

    return captured


def request_doctor_otp(client, doctor):

    return client.post(
        DOCTOR_OTP_REQUEST_URL,
        json={
            "doctor_code": doctor.doctor_code,
        },
    )


def build_doctor_challenge(
    client,
    doctor,
    delivered_otps,
):

    response = request_doctor_otp(
        client,
        doctor,
    )

    assert response.status_code == 202

    challenge_id = response.json()[
        "challenge_id"
    ]

    assert challenge_id in delivered_otps

    return {
        "challenge_id": challenge_id,
        "otp": delivered_otps[challenge_id],
    }


@pytest.fixture
def doctor_challenge(
    client,
    doctor_context,
    delivered_otps,
):

    return build_doctor_challenge(
        client,
        doctor_context["doctor"],
        delivered_otps,
    )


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


def get_doctor_session(db, doctor):

    db.expire_all()

    return db.scalar(
        select(Session).where(
            Session.doctor_id == doctor.id,
            Session.role == "doctor",
        )
    )


# ==========================================
# SECTION 1
# Doctor OTP requests and eligibility (10)
# ==========================================

def test_eligible_doctor_requests_otp(
    client,
    doctor_context,
    delivered_otps,
):

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

    challenge_id = response.json()[
        "challenge_id"
    ]

    assert challenge_id in delivered_otps


def test_unknown_doctor_no_otp_delivered(
    client,
    delivered_otps,
):

    response = client.post(
        DOCTOR_OTP_REQUEST_URL,
        json={
            "doctor_code": "DOC999999",
        },
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_unverified_doctor_no_otp_delivered(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    doctor.is_verified = False

    db_session.flush()

    response = request_doctor_otp(
        client,
        doctor,
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_inactive_doctor_no_otp_delivered(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    doctor.is_active = False

    db_session.flush()

    response = request_doctor_otp(
        client,
        doctor,
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_doctor_without_affiliation_rejected(
    client,
    db_session,
    delivered_otps,
):

    doctor = create_doctor(db_session)

    response = request_doctor_otp(
        client,
        doctor,
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_inactive_affiliation_rejected(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor_context[
        "affiliation"
    ].is_active = False

    db_session.flush()

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_inactive_hospital_rejected(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor_context[
        "hospital"
    ].is_active = False

    db_session.flush()

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

    assert delivered_otps == {}


def test_doctor_code_normalization(
    client,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    response = client.post(
        DOCTOR_OTP_REQUEST_URL,
        json={
            "doctor_code": (
                f"  {doctor.doctor_code.lower()}  "
            ),
        },
    )

    assert response.status_code == 202

    assert response.json()[
        "challenge_id"
    ] in delivered_otps


def test_doctor_otp_resend_cooldown(
    client,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    first = request_doctor_otp(
        client,
        doctor,
    )

    second = request_doctor_otp(
        client,
        doctor,
    )

    assert first.status_code == 202

    assert second.status_code == 202

    assert len(delivered_otps) == 1

    assert first.json()[
        "challenge_id"
    ] != second.json()[
        "challenge_id"
    ]


def test_doctor_otp_not_exposed(
    client,
    doctor_context,
    delivered_otps,
):

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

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


# ==========================================
# SECTION 2
# OTP verification tests (8)
# ==========================================

def test_correct_doctor_otp_login(
    client,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    assert response.json()[
        "authenticated"
    ] is True

    assert response.json()[
        "role"
    ] == "doctor"


def test_incorrect_doctor_otp_rejected(
    client,
    db_session,
    doctor_challenge,
):

    payload = {
        **doctor_challenge,
        "otp": wrong_otp(
            doctor_challenge["otp"]
        ),
    }

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=payload,
    )

    assert response.status_code == 401

    record = get_otp_record(
        db_session,
        doctor_challenge["challenge_id"],
    )

    assert record.attempt_count == 1

    assert record.consumed_at is None


def test_doctor_otp_reuse_rejected(
    client,
    doctor_challenge,
):

    first = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    second = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert first.status_code == 200

    assert second.status_code == 401


def test_expired_doctor_otp_rejected(
    client,
    db_session,
    doctor_challenge,
):

    record = get_otp_record(
        db_session,
        doctor_challenge["challenge_id"],
    )

    record.created_at = (
        utc_now() - timedelta(minutes=10)
    )

    record.expires_at = (
        utc_now() - timedelta(minutes=5)
    )

    db_session.flush()

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 401


def test_doctor_otp_attempt_limit(
    client,
    db_session,
    doctor_challenge,
):

    payload = {
        **doctor_challenge,
        "otp": wrong_otp(
            doctor_challenge["otp"]
        ),
    }

    for _ in range(
        settings.OTP_MAX_ATTEMPTS
    ):

        response = client.post(
            DOCTOR_OTP_VERIFY_URL,
            json=payload,
        )

        assert response.status_code == 401

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 401

    record = get_otp_record(
        db_session,
        doctor_challenge["challenge_id"],
    )

    assert record.attempt_count == (
        settings.OTP_MAX_ATTEMPTS
    )

    assert record.invalidated_at is not None

    assert record.consumed_at is None


def test_unknown_doctor_challenge_rejected(
    client,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json={
            "challenge_id": "f" * 32,
            "otp": "123456",
        },
    )

    assert response.status_code == 401


def test_doctor_deactivated_after_otp_request(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    doctor_context[
        "doctor"
    ].is_active = False

    db_session.flush()

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 401


def test_affiliation_removed_after_otp_request(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    doctor_context[
        "affiliation"
    ].is_active = False

    db_session.flush()

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 401


# ==========================================
# SECTION 3
# Session and cookie security tests (7)
# ==========================================

def test_doctor_session_created(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    session = get_doctor_session(
        db_session,
        doctor_context["doctor"],
    )

    assert session is not None

    assert session.role == "doctor"

    assert session.patient_id is None

    assert session.doctor_id == (
        doctor_context["doctor"].id
    )


def test_doctor_session_lifetime(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    session = get_doctor_session(
        db_session,
        doctor_context["doctor"],
    )

    assert (
        session.expires_at
        - session.created_at
    ) == timedelta(
        hours=settings.DOCTOR_SESSION_HOURS
    )


def test_doctor_session_token_hash(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    raw_token = response.cookies.get(
        settings.SESSION_COOKIE_NAME
    )

    assert raw_token is not None

    session = get_doctor_session(
        db_session,
        doctor_context["doctor"],
    )

    assert session.token_hash == hash_token(
        raw_token
    )

    assert session.token_hash != raw_token

    assert len(session.token_hash) == 64


def test_doctor_csrf_token_hash(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    raw_csrf = response.cookies.get(
        settings.CSRF_COOKIE_NAME
    )

    assert raw_csrf is not None

    session = get_doctor_session(
        db_session,
        doctor_context["doctor"],
    )

    assert session.csrf_token_hash == (
        hash_token(raw_csrf)
    )

    assert session.csrf_token_hash != raw_csrf


def test_doctor_session_cookie_httponly(
    client,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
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


def test_doctor_csrf_cookie_readable(
    client,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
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


def test_doctor_login_response_no_raw_tokens(
    client,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    session_token = response.cookies.get(
        settings.SESSION_COOKIE_NAME
    )

    csrf_token = response.cookies.get(
        settings.CSRF_COOKIE_NAME
    )

    assert session_token is not None

    assert csrf_token is not None

    assert session_token not in response.text

    assert csrf_token not in response.text

    assert response.headers[
        "cache-control"
    ] == "no-store"


# ==========================================
# SECTION 4
# Hospital affiliation tests (6)
# ==========================================

def test_doctor_identity_returned(
    client,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    doctor = doctor_context["doctor"]

    data = response.json()

    assert response.status_code == 200

    assert data["doctor"]["doctor_code"] == (
        doctor.doctor_code
    )

    assert data["doctor"]["full_name"] == (
        doctor.full_name
    )

    assert data["doctor"]["specialization"] == (
        doctor.specialization
    )

    assert data["doctor"]["is_verified"] is True

    assert data["patient"] is None


def test_single_hospital_affiliation_returned(
    client,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    hospitals = response.json()["hospitals"]

    hospital = doctor_context["hospital"]

    affiliation = doctor_context["affiliation"]

    assert response.status_code == 200

    assert len(hospitals) == 1

    assert hospitals[0]["hospital_id"] == (
        hospital.id
    )

    assert hospitals[0]["hospital_code"] == (
        hospital.hospital_code
    )

    assert hospitals[0]["hospital_name"] == (
        hospital.name
    )

    assert hospitals[0]["department"] == (
        affiliation.department
    )

    assert hospitals[0]["designation"] == (
        affiliation.designation
    )


def test_multiple_active_hospitals_returned(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    hospital_two = create_hospital(
        db_session,
        number=2,
    )

    create_affiliation(
        db_session,
        doctor,
        hospital_two,
    )

    challenge = build_doctor_challenge(
        client,
        doctor,
        delivered_otps,
    )

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=challenge,
    )

    assert response.status_code == 200

    hospitals = response.json()["hospitals"]

    assert len(hospitals) == 2

    assert {
        hospital["hospital_id"]
        for hospital in hospitals
    } == {
        doctor_context["hospital"].id,
        hospital_two.id,
    }


def test_inactive_hospital_excluded(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    hospital_two = create_hospital(
        db_session,
        number=2,
    )

    create_affiliation(
        db_session,
        doctor,
        hospital_two,
    )

    hospital_two.is_active = False

    db_session.flush()

    challenge = build_doctor_challenge(
        client,
        doctor,
        delivered_otps,
    )

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=challenge,
    )

    assert response.status_code == 200

    hospitals = response.json()["hospitals"]

    assert len(hospitals) == 1

    assert hospitals[0]["hospital_id"] == (
        doctor_context["hospital"].id
    )


def test_inactive_affiliation_excluded(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    hospital_two = create_hospital(
        db_session,
        number=2,
    )

    affiliation_two = create_affiliation(
        db_session,
        doctor,
        hospital_two,
    )

    affiliation_two.is_active = False

    db_session.flush()

    challenge = build_doctor_challenge(
        client,
        doctor,
        delivered_otps,
    )

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=challenge,
    )

    assert response.status_code == 200

    hospitals = response.json()["hospitals"]

    assert len(hospitals) == 1

    assert hospitals[0]["hospital_id"] == (
        doctor_context["hospital"].id
    )


def test_unaffiliated_hospital_not_returned(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    doctor = doctor_context["doctor"]

    another_doctor = create_doctor(
        db_session,
        number=2,
    )

    another_hospital = create_hospital(
        db_session,
        number=2,
    )

    create_affiliation(
        db_session,
        another_doctor,
        another_hospital,
    )

    challenge = build_doctor_challenge(
        client,
        doctor,
        delivered_otps,
    )

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=challenge,
    )

    assert response.status_code == 200

    hospital_ids = {
        hospital["hospital_id"]
        for hospital in response.json()["hospitals"]
    }

    assert another_hospital.id not in hospital_ids

    assert hospital_ids == {
        doctor_context["hospital"].id,
    }


# ==========================================
# SECTION 5
# Cross-role authentication protection (4)
# ==========================================

def test_patient_otp_rejected_by_doctor_endpoint(
    client,
    db_session,
    delivered_otps,
):

    patient = create_patient(db_session)

    response = client.post(
        PATIENT_OTP_REQUEST_URL,
        json={
            "dummy_aadhaar": patient.dummy_aadhaar,
        },
    )

    assert response.status_code == 202

    challenge_id = response.json()[
        "challenge_id"
    ]

    payload = {
        "challenge_id": challenge_id,
        "otp": delivered_otps[challenge_id],
    }

    rejected = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=payload,
    )

    assert rejected.status_code == 401

    record = get_otp_record(
        db_session,
        challenge_id,
    )

    assert record.consumed_at is None

    assert record.attempt_count == 0

    accepted = client.post(
        PATIENT_OTP_VERIFY_URL,
        json=payload,
    )

    assert accepted.status_code == 200

    assert accepted.json()["role"] == "patient"


def test_doctor_otp_rejected_by_patient_endpoint(
    client,
    db_session,
    doctor_challenge,
):

    rejected = client.post(
        PATIENT_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert rejected.status_code == 401

    record = get_otp_record(
        db_session,
        doctor_challenge["challenge_id"],
    )

    assert record.consumed_at is None

    assert record.attempt_count == 0

    accepted = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert accepted.status_code == 200

    assert accepted.json()["role"] == "doctor"


def test_doctor_cannot_use_patient_dob_login(
    client,
    doctor_context,
):

    response = client.post(
        PATIENT_DOB_URL,
        json={
            "dummy_aadhaar": (
                doctor_context["doctor"].doctor_code
            ),
            "date_of_birth": "2000-01-15",
        },
    )

    assert response.status_code == 422

    assert settings.SESSION_COOKIE_NAME not in (
        response.cookies
    )


def test_doctor_login_creates_no_patient_access_grant(
    client,
    db_session,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    grant_count = db_session.scalar(
        select(func.count()).select_from(
            PatientAccessGrant
        )
    )

    assert grant_count == 0


# ==========================================
# SECTION 6
# Audit logging tests (5)
# ==========================================

def test_doctor_otp_request_audited(
    client,
    db_session,
    doctor_context,
    delivered_otps,
):

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "otp_requested",
            AuditLog.outcome == "success",
        )
    )

    assert log is not None

    assert log.actor_type == "anonymous"

    assert log.event_metadata[
        "purpose"
    ] == "doctor_login"


def test_successful_doctor_login_audited(
    client,
    db_session,
    doctor_context,
    doctor_challenge,
):

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=doctor_challenge,
    )

    assert response.status_code == 200

    doctor = doctor_context["doctor"]

    logs = db_session.scalars(
        select(AuditLog).where(
            AuditLog.actor_doctor_id == doctor.id,
            AuditLog.outcome == "success",
        )
    ).all()

    actions = {
        log.action
        for log in logs
    }

    assert actions == {
        "otp_verified",
        "doctor_login",
        "session_created",
    }

    login_log = next(
        log
        for log in logs
        if log.action == "doctor_login"
    )

    assert login_log.event_metadata[
        "role"
    ] == "doctor"

    assert login_log.event_metadata[
        "verification_method"
    ] == "otp"

    assert login_log.session_id is not None


def test_failed_doctor_otp_audited(
    client,
    db_session,
    doctor_challenge,
):

    payload = {
        **doctor_challenge,
        "otp": wrong_otp(
            doctor_challenge["otp"]
        ),
    }

    response = client.post(
        DOCTOR_OTP_VERIFY_URL,
        json=payload,
    )

    assert response.status_code == 401

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "otp_verified",
            AuditLog.outcome == "failure",
        )
    )

    assert log is not None

    assert log.actor_type == "anonymous"

    assert log.event_metadata[
        "purpose"
    ] == "doctor_login"

    assert log.event_metadata[
        "reason_code"
    ] == "incorrect_otp"


def test_ineligible_doctor_request_audited(
    client,
    db_session,
    delivered_otps,
):

    response = client.post(
        DOCTOR_OTP_REQUEST_URL,
        json={
            "doctor_code": "DOC999999",
        },
    )

    assert response.status_code == 202

    assert delivered_otps == {}

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "otp_requested",
            AuditLog.outcome == "failure",
        )
    )

    assert log is not None

    assert log.event_metadata[
        "purpose"
    ] == "doctor_login"

    assert log.event_metadata[
        "reason_code"
    ] == "ineligible_identity"


def test_doctor_otp_delivery_failure_audited(
    client,
    db_session,
    doctor_context,
    monkeypatch,
):

    def failed_delivery(**kwargs):

        raise OTPDeliveryError(
            "Simulated delivery failure."
        )

    monkeypatch.setattr(
        "app.routers.doctor_auth.deliver_otp",
        failed_delivery,
    )

    response = request_doctor_otp(
        client,
        doctor_context["doctor"],
    )

    assert response.status_code == 202

    record = db_session.scalar(
        select(OTPVerification).where(
            OTPVerification.doctor_id
            == doctor_context["doctor"].id
        )
    )

    assert record is not None

    assert record.invalidated_at is not None

    log = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "otp_requested",
            AuditLog.outcome == "failure",
        )
    )

    assert log is not None

    assert log.event_metadata[
        "reason_code"
    ] == "delivery_failed"
