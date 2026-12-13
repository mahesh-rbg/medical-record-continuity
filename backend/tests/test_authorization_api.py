
from datetime import timedelta

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app

from app.core.config import settings

from app.database.mixins import utc_now
from app.database.session import get_db

from app.models.audit_log import AuditLog

from app.services.session_service import (
    create_session,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


# ==========================================
# API endpoints
# ==========================================

SESSION_URL = "/api/auth/session"

PATIENT_ME_URL = "/api/auth/patient/me"

DOCTOR_ME_URL = "/api/auth/doctor/me"

HOSPITALS_URL = "/api/auth/doctor/hospitals"

CSRF_URL = "/api/auth/csrf/check"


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
def context(db_session):

    patient = create_patient(db_session)

    doctor = create_doctor(db_session)

    hospital = create_hospital(db_session)

    affiliation = create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    return {
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
        "affiliation": affiliation,
    }


# ==========================================
# Session and cookie helpers
# ==========================================

def make_credentials(
    db,
    context,
    role,
):

    if role == "patient":

        return create_session(
            db,
            role="patient",
            patient_id=context["patient"].id,
        )

    if role == "doctor":

        return create_session(
            db,
            role="doctor",
            doctor_id=context["doctor"].id,
        )

    raise ValueError("Unsupported role.")


def set_client_cookies(
    client,
    credentials,
):

    client.cookies.clear()

    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )

    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )


def authenticate(
    client,
    db,
    context,
    role,
):

    credentials = make_credentials(
        db,
        context,
        role,
    )

    set_client_cookies(
        client,
        credentials,
    )

    return credentials


def hospital_url(hospital_id):

    return f"{HOSPITALS_URL}/{hospital_id}"


def expire_session(session):

    now = utc_now()

    session.created_at = (
        now - timedelta(hours=48)
    )

    session.expires_at = (
        now - timedelta(hours=24)
    )

    session.last_activity_at = (
        session.created_at
    )


def get_latest_audit(db, action):

    db.expire_all()

    return db.scalar(
        select(AuditLog)
        .where(AuditLog.action == action)
        .order_by(AuditLog.id.desc())
        .limit(1)
    )


# ==========================================
# SECTION 1
# Session authentication and validity (12)
# ==========================================

@pytest.mark.parametrize(
    "scenario,expected_status",
    [
        ("missing_cookie", 401),
        ("invalid_cookie", 401),
        ("oversized_cookie", 401),
        ("valid_patient", 200),
        ("valid_doctor", 200),
        ("expired_patient", 401),
        ("expired_doctor", 401),
        ("revoked_patient", 401),
        ("revoked_doctor", 401),
        ("inactive_patient", 401),
        ("inactive_doctor", 401),
        ("unverified_doctor", 401),
    ],
)
def test_session_authentication(
    client,
    db_session,
    context,
    scenario,
    expected_status,
):

    endpoint = PATIENT_ME_URL

    if scenario == "missing_cookie":

        client.cookies.clear()

    elif scenario == "invalid_cookie":

        client.cookies.set(
            settings.SESSION_COOKIE_NAME,
            "invalid-session-token",
        )

    elif scenario == "oversized_cookie":

        client.cookies.set(
            settings.SESSION_COOKIE_NAME,
            "x" * 129,
        )

    else:

        role = (
            "doctor"
            if scenario.endswith("doctor")
            else "patient"
        )

        endpoint = (
            DOCTOR_ME_URL
            if role == "doctor"
            else PATIENT_ME_URL
        )

        credentials = authenticate(
            client,
            db_session,
            context,
            role,
        )

        session = credentials.session

        if scenario.startswith("expired"):

            expire_session(session)

        elif scenario.startswith("revoked"):

            session.revoked_at = utc_now()

        elif scenario == "inactive_patient":

            context["patient"].is_active = False

        elif scenario == "inactive_doctor":

            context["doctor"].is_active = False

        elif scenario == "unverified_doctor":

            context["doctor"].is_verified = False

        db_session.flush()

    response = client.get(endpoint)

    assert response.status_code == expected_status

    if expected_status == 401:

        assert response.json() == {
            "detail": "Authentication required.",
        }

        assert response.headers[
            "cache-control"
        ] == "no-store"


# ==========================================
# SECTION 2
# Patient and doctor role isolation (10)
# ==========================================

@pytest.mark.parametrize(
    "role,target,expected_status",
    [
        ("patient", "patient_me", 200),
        ("patient", "doctor_me", 403),
        ("patient", "hospitals", 403),
        ("patient", "hospital_detail", 403),
        ("doctor", "patient_me", 403),
        ("doctor", "doctor_me", 200),
        ("doctor", "hospitals", 200),
        ("doctor", "hospital_detail", 200),
        ("anonymous", "patient_me", 401),
        ("anonymous", "doctor_me", 401),
    ],
)
def test_role_isolation(
    client,
    db_session,
    context,
    role,
    target,
    expected_status,
):

    if role != "anonymous":

        authenticate(
            client,
            db_session,
            context,
            role,
        )

    endpoints = {
        "patient_me": PATIENT_ME_URL,
        "doctor_me": DOCTOR_ME_URL,
        "hospitals": HOSPITALS_URL,
        "hospital_detail": hospital_url(
            context["hospital"].id
        ),
    }

    response = client.get(
        endpoints[target]
    )

    assert response.status_code == expected_status

    if expected_status == 403:

        assert response.json() == {
            "detail": "Permission denied.",
        }

    if expected_status == 401:

        assert response.json() == {
            "detail": "Authentication required.",
        }


# ==========================================
# SECTION 3
# CSRF protection (14)
# ==========================================

@pytest.mark.parametrize(
    "scenario,expected_status",
    [
        ("valid_patient", 200),
        ("valid_doctor", 200),
        ("missing_header", 403),
        ("missing_cookie", 403),
        ("missing_both", 403),
        ("incorrect_header", 403),
        ("incorrect_cookie", 403),
        ("matching_fake_tokens", 403),
        ("other_session_token", 403),
        ("oversized_header", 403),
        ("oversized_cookie", 403),
        ("anonymous", 401),
        ("expired_session", 401),
        ("revoked_session", 401),
    ],
)
def test_csrf_protection(
    client,
    db_session,
    context,
    scenario,
    expected_status,
):

    headers = {}

    if scenario != "anonymous":

        role = (
            "doctor"
            if scenario == "valid_doctor"
            else "patient"
        )

        credentials = authenticate(
            client,
            db_session,
            context,
            role,
        )

        headers[
            settings.CSRF_HEADER_NAME
        ] = credentials.csrf_token

        if scenario == "missing_header":

            headers.clear()

        elif scenario == "missing_cookie":

            client.cookies.delete(
                settings.CSRF_COOKIE_NAME
            )

        elif scenario == "missing_both":

            headers.clear()

            client.cookies.delete(
                settings.CSRF_COOKIE_NAME
            )

        elif scenario == "incorrect_header":

            headers[
                settings.CSRF_HEADER_NAME
            ] = "incorrect-csrf-token"

        elif scenario == "incorrect_cookie":

            client.cookies.set(
                settings.CSRF_COOKIE_NAME,
                "incorrect-csrf-token",
            )

        elif scenario == "matching_fake_tokens":

            fake_token = "matching-fake-token"

            client.cookies.set(
                settings.CSRF_COOKIE_NAME,
                fake_token,
            )

            headers[
                settings.CSRF_HEADER_NAME
            ] = fake_token

        elif scenario == "other_session_token":

            other_credentials = make_credentials(
                db_session,
                context,
                role,
            )

            other_token = (
                other_credentials.csrf_token
            )

            client.cookies.set(
                settings.CSRF_COOKIE_NAME,
                other_token,
            )

            headers[
                settings.CSRF_HEADER_NAME
            ] = other_token

        elif scenario == "oversized_header":

            headers[
                settings.CSRF_HEADER_NAME
            ] = "x" * 129

        elif scenario == "oversized_cookie":

            client.cookies.set(
                settings.CSRF_COOKIE_NAME,
                "x" * 129,
            )

        elif scenario == "expired_session":

            expire_session(
                credentials.session
            )

        elif scenario == "revoked_session":

            credentials.session.revoked_at = (
                utc_now()
            )

        db_session.flush()

    response = client.post(
        CSRF_URL,
        headers=headers,
    )

    assert response.status_code == expected_status

    if expected_status == 200:

        assert response.json() == {
            "message": "CSRF validation successful.",
        }

    elif expected_status == 403:

        assert response.json() == {
            "detail": "CSRF validation failed.",
        }

    elif expected_status == 401:

        assert response.json() == {
            "detail": "Authentication required.",
        }

    assert response.headers[
        "cache-control"
    ] == "no-store"


# ==========================================
# SECTION 4
# Hospital affiliation authorization (12)
# ==========================================

@pytest.mark.parametrize(
    "scenario,expected_status",
    [
        ("authorized_primary", 200),
        ("authorized_secondary", 200),
        ("unaffiliated_hospital", 403),
        ("unknown_hospital", 403),
        ("inactive_hospital", 403),
        ("inactive_affiliation", 403),
        ("last_affiliation_removed", 401),
        ("last_hospital_deactivated", 401),
        ("patient_access", 403),
        ("anonymous_access", 401),
        ("zero_hospital_id", 422),
        ("negative_hospital_id", 422),
    ],
)
def test_hospital_authorization(
    client,
    db_session,
    context,
    scenario,
    expected_status,
):

    doctor = context["doctor"]

    hospital = context["hospital"]

    hospital_two = create_hospital(
        db_session,
        number=2,
    )

    hospital_id = hospital.id

    if scenario in {
        "authorized_secondary",
        "inactive_hospital",
        "inactive_affiliation",
    }:

        affiliation_two = create_affiliation(
            db_session,
            doctor,
            hospital_two,
        )

        hospital_id = hospital_two.id

    if scenario == "patient_access":

        authenticate(
            client,
            db_session,
            context,
            "patient",
        )

    elif scenario != "anonymous_access":

        authenticate(
            client,
            db_session,
            context,
            "doctor",
        )

    if scenario == "unaffiliated_hospital":

        hospital_id = hospital_two.id

    elif scenario == "unknown_hospital":

        hospital_id = 9223372036854775807

    elif scenario == "inactive_hospital":

        hospital_two.is_active = False

    elif scenario == "inactive_affiliation":

        affiliation_two.is_active = False

    elif scenario == "last_affiliation_removed":

        context["affiliation"].is_active = False

    elif scenario == "last_hospital_deactivated":

        hospital.is_active = False

    elif scenario == "zero_hospital_id":

        hospital_id = 0

    elif scenario == "negative_hospital_id":

        hospital_id = -1

    db_session.flush()

    response = client.get(
        hospital_url(hospital_id)
    )

    assert response.status_code == expected_status

    if expected_status == 200:

        data = response.json()

        assert data["hospital_id"] == hospital_id

        expected_hospital = (
            hospital_two
            if scenario == "authorized_secondary"
            else hospital
        )

        assert data["hospital_code"] == (
            expected_hospital.hospital_code
        )

        assert data["hospital_name"] == (
            expected_hospital.name
        )

    elif expected_status == 403:

        assert response.json() == {
            "detail": "Permission denied.",
        }

    elif expected_status == 401:

        assert response.json() == {
            "detail": "Authentication required.",
        }


# ==========================================
# SECTION 5
# Session status and identity responses (6)
# ==========================================

@pytest.mark.parametrize(
    "scenario",
    [
        "anonymous",
        "invalid_session",
        "patient",
        "doctor",
    ],
)
def test_session_status_response(
    client,
    db_session,
    context,
    scenario,
):

    if scenario == "invalid_session":

        client.cookies.set(
            settings.SESSION_COOKIE_NAME,
            "invalid-session-token",
        )

    elif scenario in {"patient", "doctor"}:

        credentials = authenticate(
            client,
            db_session,
            context,
            scenario,
        )

    response = client.get(SESSION_URL)

    assert response.status_code == 200

    assert response.headers[
        "cache-control"
    ] == "no-store"

    data = response.json()

    assert set(data) == {
        "authenticated",
        "role",
        "expires_at",
        "patient",
        "doctor",
    }

    if scenario in {
        "anonymous",
        "invalid_session",
    }:

        assert data == {
            "authenticated": False,
            "role": None,
            "expires_at": None,
            "patient": None,
            "doctor": None,
        }

    else:

        assert data["authenticated"] is True

        assert data["role"] == scenario

        assert data["expires_at"] is not None

        assert credentials.session_token not in (
            response.text
        )

        assert credentials.csrf_token not in (
            response.text
        )

        if scenario == "patient":

            assert data["patient"][
                "patient_code"
            ] == context["patient"].patient_code

            assert data["doctor"] is None

        else:

            assert data["doctor"][
                "doctor_code"
            ] == context["doctor"].doctor_code

            assert data["patient"] is None


def test_patient_identity_response(
    client,
    db_session,
    context,
):

    authenticate(
        client,
        db_session,
        context,
        "patient",
    )

    response = client.get(PATIENT_ME_URL)

    assert response.status_code == 200

    assert response.json() == {
        "patient_code": (
            context["patient"].patient_code
        ),
        "full_name": (
            context["patient"].full_name
        ),
    }

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_doctor_identity_response(
    client,
    db_session,
    context,
):

    authenticate(
        client,
        db_session,
        context,
        "doctor",
    )

    response = client.get(DOCTOR_ME_URL)

    assert response.status_code == 200

    doctor = context["doctor"]

    assert response.json() == {
        "doctor_code": doctor.doctor_code,
        "full_name": doctor.full_name,
        "specialization": doctor.specialization,
        "is_verified": True,
    }

    assert response.headers[
        "cache-control"
    ] == "no-store"


# ==========================================
# SECTION 6
# Security denial audit logging (6)
# ==========================================

def test_anonymous_denial_audited(
    client,
    db_session,
):

    response = client.get(PATIENT_ME_URL)

    assert response.status_code == 401

    log = get_latest_audit(
        db_session,
        "authorization_denied",
    )

    assert log is not None

    assert log.actor_type == "anonymous"

    assert log.outcome == "denied"

    assert log.session_id is None

    assert log.event_metadata[
        "reason_code"
    ] == "invalid_session"


def test_patient_role_denial_audited(
    client,
    db_session,
    context,
):

    credentials = authenticate(
        client,
        db_session,
        context,
        "patient",
    )

    response = client.get(DOCTOR_ME_URL)

    assert response.status_code == 403

    log = get_latest_audit(
        db_session,
        "authorization_denied",
    )

    assert log is not None

    assert log.actor_type == "patient"

    assert log.actor_patient_id == (
        context["patient"].id
    )

    assert log.actor_doctor_id is None

    assert log.session_id == (
        credentials.session.id
    )

    assert log.outcome == "denied"

    assert log.event_metadata[
        "reason_code"
    ] == "unauthorized"


def test_doctor_role_denial_audited(
    client,
    db_session,
    context,
):

    credentials = authenticate(
        client,
        db_session,
        context,
        "doctor",
    )

    response = client.get(PATIENT_ME_URL)

    assert response.status_code == 403

    log = get_latest_audit(
        db_session,
        "authorization_denied",
    )

    assert log is not None

    assert log.actor_type == "doctor"

    assert log.actor_doctor_id == (
        context["doctor"].id
    )

    assert log.actor_patient_id is None

    assert log.session_id == (
        credentials.session.id
    )

    assert log.outcome == "denied"

    assert log.event_metadata[
        "reason_code"
    ] == "unauthorized"


def test_csrf_denial_audited(
    client,
    db_session,
    context,
):

    credentials = authenticate(
        client,
        db_session,
        context,
        "doctor",
    )

    response = client.post(CSRF_URL)

    assert response.status_code == 403

    log = get_latest_audit(
        db_session,
        "csrf_validation_failed",
    )

    assert log is not None

    assert log.actor_type == "doctor"

    assert log.actor_doctor_id == (
        context["doctor"].id
    )

    assert log.session_id == (
        credentials.session.id
    )

    assert log.outcome == "denied"

    assert log.event_metadata[
        "reason_code"
    ] == "invalid_csrf"


def test_hospital_denial_audited(
    client,
    db_session,
    context,
):

    credentials = authenticate(
        client,
        db_session,
        context,
        "doctor",
    )

    other_hospital = create_hospital(
        db_session,
        number=2,
    )

    response = client.get(
        hospital_url(other_hospital.id)
    )

    assert response.status_code == 403

    log = get_latest_audit(
        db_session,
        "authorization_denied",
    )

    assert log is not None

    assert log.actor_type == "doctor"

    assert log.actor_doctor_id == (
        context["doctor"].id
    )

    assert log.session_id == (
        credentials.session.id
    )

    assert log.outcome == "denied"

    assert log.event_metadata[
        "reason_code"
    ] == "invalid_affiliation"


def test_security_audit_contains_no_raw_tokens(
    client,
    db_session,
    context,
):

    credentials = authenticate(
        client,
        db_session,
        context,
        "patient",
    )

    response = client.post(
        CSRF_URL,
        headers={
            settings.CSRF_HEADER_NAME:
                "invalid-secret-csrf-token",
        },
    )

    assert response.status_code == 403

    log = get_latest_audit(
        db_session,
        "csrf_validation_failed",
    )

    assert log is not None

    logged_content = repr({
        "description": log.description,
        "event_metadata": log.event_metadata,
        "user_agent": log.user_agent,
    })

    assert credentials.session_token not in (
        logged_content
    )

    assert credentials.csrf_token not in (
        logged_content
    )

    assert "invalid-secret-csrf-token" not in (
        logged_content
    )

    assert log.event_metadata == {
        "reason_code": "invalid_csrf",
    }
