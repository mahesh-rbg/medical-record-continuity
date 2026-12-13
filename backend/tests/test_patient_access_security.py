
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.database.mixins import utc_now
from app.database.session import get_db
from app.main import app

from app.models import (
    PatientAccessGrant,
    OTPVerification,
)

from app.services.session_service import create_session

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


AUTH = "/api/auth"
ACCESS = f"{AUTH}/doctor/patient-access"


@pytest.fixture
def context(db_session):
    patient = create_patient(db_session, number=1)

    doctor = create_doctor(db_session, number=1)
    hospital = create_hospital(db_session, number=1)

    create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    other_hospital = create_hospital(
        db_session,
        number=2,
    )

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=doctor.id,
    )

    return {
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
        "other_hospital": other_hospital,
        "credentials": credentials,
    }


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(
            app,
            base_url="http://localhost",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


def authenticate(client, credentials):
    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )

    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )

    return {
        settings.CSRF_HEADER_NAME:
            credentials.csrf_token,
    }


@pytest.fixture
def doctor_headers(client, context):
    return authenticate(
        client,
        context["credentials"],
    )


@pytest.fixture
def dob_payload(context):
    patient = context["patient"]

    return {
        "dummy_aadhaar": patient.dummy_aadhaar,
        "date_of_birth":
            patient.date_of_birth.isoformat(),
        "hospital_id": context["hospital"].id,
        "access_reason": "Medical history review",
    }


@pytest.fixture
def otp_payload(dob_payload):
    return {
        key: value
        for key, value in dob_payload.items()
        if key != "date_of_birth"
    }


@pytest.fixture
def delivered_otps(monkeypatch):
    delivered = {}

    def fake_delivery(*, otp, challenge_id):
        delivered[challenge_id] = otp

    monkeypatch.setattr(
        "app.routers.patient_access.deliver_otp",
        fake_delivery,
    )

    return delivered


def create_grant(client, headers, payload):
    response = client.post(
        f"{ACCESS}/dob",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()["grant_id"]


def request_otp(
    client,
    headers,
    payload,
    delivered_otps,
):
    response = client.post(
        f"{ACCESS}/otp/request",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 202, response.text

    challenge_id = response.json()["challenge_id"]

    assert challenge_id in delivered_otps

    return {
        "challenge_id": challenge_id,
        "otp": delivered_otps[challenge_id],
        "hospital_id": payload["hospital_id"],
        "access_reason": payload["access_reason"],
    }


# -----------------------------------------
# DOB verification
# -----------------------------------------

def test_valid_dob(
    client, doctor_headers, dob_payload,
):
    grant_id = create_grant(
        client, doctor_headers, dob_payload,
    )

    response = client.get(
        f"{ACCESS}/grants/{grant_id}",
    )

    assert response.status_code == 200
    assert response.json()["verification_method"] == "dob"


def test_incorrect_dob(
    client, doctor_headers, dob_payload,
):
    dob_payload["date_of_birth"] = "1990-01-01"

    response = client.post(
        f"{ACCESS}/dob",
        json=dob_payload,
        headers=doctor_headers,
    )

    assert response.status_code == 401


def test_unauthorized_hospital(
    client, doctor_headers, dob_payload, context,
):
    dob_payload["hospital_id"] = (
        context["other_hospital"].id
    )

    response = client.post(
        f"{ACCESS}/dob",
        json=dob_payload,
        headers=doctor_headers,
    )

    assert response.status_code == 403


# -----------------------------------------
# Authentication and CSRF
# -----------------------------------------

def test_missing_csrf(
    client, doctor_headers, dob_payload,
):
    response = client.post(
        f"{ACCESS}/dob",
        json=dob_payload,
    )

    assert response.status_code == 403


def test_incorrect_csrf(
    client, doctor_headers, dob_payload,
):
    response = client.post(
        f"{ACCESS}/dob",
        json=dob_payload,
        headers={
            settings.CSRF_HEADER_NAME: "invalid-token",
        },
    )

    assert response.status_code == 403


def test_unauthenticated_access(client):
    response = client.get(f"{ACCESS}/grants")

    assert response.status_code == 401


def test_patient_cannot_access_doctor_api(
    client, db_session, context,
):
    credentials = create_session(
        db_session,
        role="patient",
        patient_id=context["patient"].id,
    )

    authenticate(client, credentials)

    response = client.get(f"{ACCESS}/grants")

    assert response.status_code == 403


# -----------------------------------------
# OTP security
# -----------------------------------------

def test_valid_otp(
    client,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    response = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=doctor_headers,
    )

    assert response.status_code == 200
    assert response.json()["verification_method"] == "otp"


def test_incorrect_otp(
    client,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    payload["otp"] = (
        "000000"
        if payload["otp"] != "000000"
        else "111111"
    )

    response = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=doctor_headers,
    )

    assert response.status_code == 401


def test_otp_replay(
    client,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    first = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=doctor_headers,
    )

    assert first.status_code == 200

    second = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=doctor_headers,
    )

    assert second.status_code == 401


def test_otp_cross_session(
    client,
    db_session,
    context,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    second_session = create_session(
        db_session,
        role="doctor",
        doctor_id=context["doctor"].id,
    )

    headers = authenticate(
        client,
        second_session,
    )

    response = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401


def test_otp_modified_access_reason(
    client,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    payload["access_reason"] = (
        "Different consultation reason"
    )

    response = client.post(
        f"{ACCESS}/otp/verify",
        json=payload,
        headers=doctor_headers,
    )

    assert response.status_code == 401


# -----------------------------------------
# Grant security
# -----------------------------------------

def test_expired_grant(
    client,
    db_session,
    doctor_headers,
    dob_payload,
):
    grant_id = create_grant(
        client,
        doctor_headers,
        dob_payload,
    )

    grant = db_session.get(
        PatientAccessGrant,
        grant_id,
    )

    grant.created_at = utc_now() - timedelta(minutes=40)
    grant.expires_at = utc_now() - timedelta(minutes=10)

    db_session.flush()

    response = client.get(
        f"{ACCESS}/grants/{grant_id}",
    )

    assert response.status_code == 403


def test_cross_session_grant_access(
    client,
    db_session,
    context,
    doctor_headers,
    dob_payload,
):
    grant_id = create_grant(
        client,
        doctor_headers,
        dob_payload,
    )

    second_session = create_session(
        db_session,
        role="doctor",
        doctor_id=context["doctor"].id,
    )

    authenticate(client, second_session)

    response = client.get(
        f"{ACCESS}/grants/{grant_id}",
    )

    assert response.status_code == 403


def test_individual_revocation(
    client,
    doctor_headers,
    dob_payload,
):
    grant_id = create_grant(
        client,
        doctor_headers,
        dob_payload,
    )

    response = client.post(
        f"{ACCESS}/grants/{grant_id}/revoke",
        headers=doctor_headers,
    )

    assert response.status_code == 200

    response = client.get(
        f"{ACCESS}/grants/{grant_id}",
    )

    assert response.status_code == 403


def test_bulk_revocation(
    client,
    doctor_headers,
    dob_payload,
):
    create_grant(
        client,
        doctor_headers,
        dob_payload,
    )

    response = client.post(
        f"{ACCESS}/grants/revoke-all",
        headers=doctor_headers,
    )

    assert response.status_code == 200

    response = client.get(f"{ACCESS}/grants")

    assert response.status_code == 200
    assert response.json() == []


# -----------------------------------------
# Logout security
# -----------------------------------------

def test_logout_revokes_active_grant(
    client,
    db_session,
    doctor_headers,
    dob_payload,
):
    grant_id = create_grant(
        client,
        doctor_headers,
        dob_payload,
    )

    response = client.post(
        f"{AUTH}/logout",
        headers=doctor_headers,
    )

    assert response.status_code == 200

    db_session.expire_all()

    grant = db_session.get(
        PatientAccessGrant,
        grant_id,
    )

    assert grant.revoked_at is not None


def test_logged_out_session_reuse(
    client,
    context,
    doctor_headers,
):
    response = client.post(
        f"{AUTH}/logout",
        headers=doctor_headers,
    )

    assert response.status_code == 200

    authenticate(
        client,
        context["credentials"],
    )

    response = client.get(f"{AUTH}/doctor/me")

    assert response.status_code == 401


def test_logout_invalidates_pending_otp(
    client,
    db_session,
    doctor_headers,
    otp_payload,
    delivered_otps,
):
    payload = request_otp(
        client,
        doctor_headers,
        otp_payload,
        delivered_otps,
    )

    response = client.post(
        f"{AUTH}/logout",
        headers=doctor_headers,
    )

    assert response.status_code == 200

    db_session.expire_all()

    verification = (
        db_session.query(OTPVerification)
        .filter_by(
            challenge_id=payload["challenge_id"],
        )
        .one()
    )

    assert verification.invalidated_at is not None
