
from datetime import timedelta
from http.cookies import SimpleCookie

import pytest

from fastapi import Response
from sqlalchemy import select

from app.core.config import settings

from app.core.security import hash_token

from app.core.cookies import (
    calculate_cookie_max_age,
    set_auth_cookies,
    clear_auth_cookies,
)

from app.database.mixins import utc_now

from app.models.session import Session

from app.models.patient_access_grant import (
    PatientAccessGrant,
)

from app.services.session_service import (
    InvalidIdentityError,
    create_session,
    get_session_by_token,
    is_session_valid,
    validate_csrf_token,
    update_session_activity,
    revoke_session,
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
def patient_credentials(db_session, patient):

    return create_session(
        db_session,
        role="patient",
        patient_id=patient.id,
    )


@pytest.fixture
def doctor_credentials(
    db_session,
    doctor_context,
):

    return create_session(
        db_session,
        role="doctor",
        doctor_id=doctor_context["doctor"].id,
    )


def read_cookies(response):

    cookies = SimpleCookie()

    for name, value in response.raw_headers:

        if name.lower() == b"set-cookie":
            cookies.load(value.decode("latin-1"))

    return cookies


# ==========================================
# Session creation tests (10)
# ==========================================

def test_create_patient_session(
    patient_credentials,
    patient,
):

    session = patient_credentials.session

    assert session.id is not None
    assert session.role == "patient"
    assert session.patient_id == patient.id
    assert session.doctor_id is None


def test_create_doctor_session(
    doctor_credentials,
    doctor_context,
):

    session = doctor_credentials.session

    assert session.role == "doctor"

    assert session.doctor_id == (
        doctor_context["doctor"].id
    )

    assert session.patient_id is None


def test_patient_session_duration(
    patient_credentials,
):

    session = patient_credentials.session

    assert (
        session.expires_at - session.created_at
    ) == timedelta(
        hours=settings.PATIENT_SESSION_HOURS
    )


def test_doctor_session_duration(
    doctor_credentials,
):

    session = doctor_credentials.session

    assert (
        session.expires_at - session.created_at
    ) == timedelta(
        hours=settings.DOCTOR_SESSION_HOURS
    )


def test_session_stores_only_token_hashes(
    patient_credentials,
):

    credentials = patient_credentials
    session = credentials.session

    assert session.token_hash == hash_token(
        credentials.session_token
    )

    assert session.csrf_token_hash == hash_token(
        credentials.csrf_token
    )

    assert session.token_hash != (
        credentials.session_token
    )

    assert session.csrf_token_hash != (
        credentials.csrf_token
    )


def test_missing_patient_identity_rejected(
    db_session,
):

    with pytest.raises(InvalidIdentityError):

        create_session(
            db_session,
            role="patient",
        )


def test_mixed_session_identity_rejected(
    db_session,
    patient,
    doctor_context,
):

    with pytest.raises(InvalidIdentityError):

        create_session(
            db_session,
            role="patient",
            patient_id=patient.id,
            doctor_id=doctor_context["doctor"].id,
        )


def test_inactive_patient_rejected(
    db_session,
    patient,
):

    patient.is_active = False
    db_session.flush()

    with pytest.raises(InvalidIdentityError):

        create_session(
            db_session,
            role="patient",
            patient_id=patient.id,
        )


def test_unverified_doctor_rejected(
    db_session,
    doctor_context,
):

    doctor = doctor_context["doctor"]
    doctor.is_verified = False

    db_session.flush()

    with pytest.raises(InvalidIdentityError):

        create_session(
            db_session,
            role="doctor",
            doctor_id=doctor.id,
        )


def test_doctor_without_affiliation_rejected(
    db_session,
):

    doctor = create_doctor(db_session)

    with pytest.raises(InvalidIdentityError):

        create_session(
            db_session,
            role="doctor",
            doctor_id=doctor.id,
        )


# ==========================================
# Session retrieval tests (6)
# ==========================================

def test_retrieve_valid_session(
    db_session,
    patient_credentials,
):

    session = get_session_by_token(
        db_session,
        patient_credentials.session_token,
    )

    assert session is not None

    assert session.id == (
        patient_credentials.session.id
    )


def test_invalid_session_token_rejected(
    db_session,
):

    assert get_session_by_token(
        db_session,
        "invalid-token",
    ) is None


def test_missing_session_token_rejected(
    db_session,
):

    assert get_session_by_token(
        db_session,
        None,
    ) is None


def test_expired_session_rejected(
    db_session,
    patient_credentials,
):

    session = patient_credentials.session

    session.created_at = (
        utc_now() - timedelta(days=2)
    )

    session.expires_at = (
        utc_now() - timedelta(days=1)
    )

    session.last_activity_at = session.created_at

    db_session.flush()

    assert get_session_by_token(
        db_session,
        patient_credentials.session_token,
    ) is None


def test_revoked_session_rejected(
    db_session,
    patient_credentials,
):

    revoke_session(
        db_session,
        patient_credentials.session,
    )

    assert get_session_by_token(
        db_session,
        patient_credentials.session_token,
    ) is None


def test_deactivated_patient_session_rejected(
    db_session,
    patient,
    patient_credentials,
):

    patient.is_active = False
    db_session.flush()

    assert not is_session_valid(
        db_session,
        patient_credentials.session,
    )


# ==========================================
# CSRF verification tests (4)
# ==========================================

def test_correct_csrf_token(
    patient_credentials,
):

    assert validate_csrf_token(
        patient_credentials.session,
        patient_credentials.csrf_token,
    )


def test_incorrect_csrf_token(
    patient_credentials,
):

    assert not validate_csrf_token(
        patient_credentials.session,
        "incorrect-token",
    )


def test_missing_csrf_token(
    patient_credentials,
):

    assert not validate_csrf_token(
        patient_credentials.session,
        None,
    )


def test_csrf_token_from_another_session(
    db_session,
    patient,
    patient_credentials,
):

    second = create_session(
        db_session,
        role="patient",
        patient_id=patient.id,
    )

    assert not validate_csrf_token(
        patient_credentials.session,
        second.csrf_token,
    )


# ==========================================
# Session activity and revocation tests (5)
# ==========================================

def test_update_session_activity(
    db_session,
    patient_credentials,
):

    session = patient_credentials.session

    session.last_activity_at = (
        session.created_at - timedelta(minutes=1)
    )

    previous = session.last_activity_at

    update_session_activity(
        db_session,
        session,
    )

    assert session.last_activity_at > previous


def test_revoke_session(
    db_session,
    patient_credentials,
):

    session = patient_credentials.session

    revoke_session(db_session, session)

    assert session.revoked_at is not None


def test_session_revocation_is_idempotent(
    db_session,
    patient_credentials,
):

    session = patient_credentials.session

    revoke_session(db_session, session)

    first_revocation = session.revoked_at

    revoke_session(db_session, session)

    assert session.revoked_at == first_revocation


def test_revoke_session_revokes_access_grants(
    db_session,
    patient,
    doctor_context,
    doctor_credentials,
):

    now = utc_now()

    grant = PatientAccessGrant(
        patient_id=patient.id,
        doctor_id=doctor_context["doctor"].id,
        hospital_id=doctor_context["hospital"].id,
        session_id=doctor_credentials.session.id,
        verification_method="dob",
        access_reason="Fictional consultation",
        created_at=now,
        expires_at=now + timedelta(minutes=30),
    )

    db_session.add(grant)
    db_session.flush()

    revoke_session(
        db_session,
        doctor_credentials.session,
    )

    db_session.refresh(grant)

    assert grant.revoked_at is not None
    assert grant.revocation_reason == "User logout"


def test_revoked_session_remains_in_database(
    db_session,
    patient_credentials,
):

    session = patient_credentials.session

    revoke_session(db_session, session)

    statement = select(Session).where(
        Session.id == session.id
    )

    stored = db_session.scalar(statement)

    assert stored is not None
    assert stored.revoked_at is not None


# ==========================================
# Cookie utility tests (5)
# ==========================================

def test_cookie_max_age():

    expires_at = utc_now() + timedelta(
        minutes=10
    )

    max_age = calculate_cookie_max_age(
        expires_at
    )

    assert 590 <= max_age <= 600


def test_expired_cookie_max_age():

    expires_at = utc_now() - timedelta(
        minutes=1
    )

    assert calculate_cookie_max_age(
        expires_at
    ) == 0


def test_session_cookie_is_httponly(
    patient_credentials,
):

    response = Response()

    set_auth_cookies(
        response,
        session_token=(
            patient_credentials.session_token
        ),
        csrf_token=(
            patient_credentials.csrf_token
        ),
        expires_at=(
            patient_credentials.session.expires_at
        ),
    )

    cookies = read_cookies(response)

    cookie = cookies[
        settings.SESSION_COOKIE_NAME
    ]

    assert cookie["httponly"]

    assert cookie.value == (
        patient_credentials.session_token
    )

    assert cookie["samesite"] == (
        settings.COOKIE_SAMESITE
    )

    assert bool(cookie["secure"]) == (
        settings.COOKIE_SECURE
    )


def test_csrf_cookie_is_javascript_readable(
    patient_credentials,
):

    response = Response()

    set_auth_cookies(
        response,
        session_token=(
            patient_credentials.session_token
        ),
        csrf_token=(
            patient_credentials.csrf_token
        ),
        expires_at=(
            patient_credentials.session.expires_at
        ),
    )

    cookies = read_cookies(response)

    cookie = cookies[
        settings.CSRF_COOKIE_NAME
    ]

    assert not cookie["httponly"]

    assert cookie.value == (
        patient_credentials.csrf_token
    )


def test_clear_authentication_cookies():

    response = Response()

    clear_auth_cookies(response)

    cookies = read_cookies(response)

    session_cookie = cookies[
        settings.SESSION_COOKIE_NAME
    ]

    csrf_cookie = cookies[
        settings.CSRF_COOKIE_NAME
    ]

    assert session_cookie["max-age"] == "0"
    assert csrf_cookie["max-age"] == "0"
