
from datetime import datetime, timedelta, timezone

import pytest

from sqlalchemy import select

from app.models import PatientAccessGrant

from app.services.session_service import (
    create_session,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_doctor_dashboard_api import (
    client,
    doctor_context,
    doctor_client,
    settings,
)


BASE = "/api/auth/doctor/patient-access"


@pytest.fixture
def patient(db_session):

    return create_patient(
        db_session,
        number=401,
    )


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


def csrf_headers(client):

    return {
        settings.CSRF_HEADER_NAME:
            client.cookies.get(
                settings.CSRF_COOKIE_NAME
            )
    }


def authenticate_doctor(
    client,
    db_session,
    doctor,
):

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=doctor.id,
    )

    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )

    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )

    return credentials


def verify_patient(
    client,
    patient,
    hospital_id,
    date_of_birth=None,
):

    return client.post(
        f"{BASE}/dob",
        json={
            "dummy_aadhaar": patient.dummy_aadhaar,
            "date_of_birth": (
                date_of_birth
                or patient.date_of_birth.isoformat()
            ),
            "hospital_id": hospital_id,
            "access_reason": (
                "Fictional clinical consultation"
            ),
        },
        headers=csrf_headers(client),
    )


def active_patients(
    client,
    hospital_id,
):

    return client.get(
        f"/api/doctor/hospitals/"
        f"{hospital_id}/active-patients"
    )


def dashboard_counts(
    client,
    hospital_id,
):

    response = client.get(
        f"/api/doctor/hospitals/"
        f"{hospital_id}/dashboard"
    )

    assert response.status_code == 200

    return response.json()["counts"]


def create_grant(
    client,
    patient,
    hospital_id,
):

    response = verify_patient(
        client,
        patient,
        hospital_id,
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()["grant_id"]


# ============================================================
# SUCCESSFUL PATIENT VERIFICATION
# ============================================================

def test_verified_patient_appears_in_active_list(
    doctor_client,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    response = active_patients(
        doctor_client,
        hospital.id,
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["grant_id"] == grant_id

    assert (
        data[0]["patient_code"]
        == patient.patient_code
    )

    assert (
        data[0]["patient_name"]
        == patient.full_name
    )

    assert data[0]["hospital_id"] == hospital.id
    assert data[0]["verification_method"] == "dob"

    assert (
        0 < data[0]["remaining_seconds"]
        <= settings.PATIENT_ACCESS_MINUTES * 60
    )


def test_active_grant_dashboard_count(
    doctor_client,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    before = dashboard_counts(
        doctor_client,
        hospital.id,
    )

    assert before["active_patient_access_grants"] == 0

    create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    after = dashboard_counts(
        doctor_client,
        hospital.id,
    )

    assert after["active_patient_access_grants"] == 1


def test_multiple_verified_patients(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    other_patient = create_patient(
        db_session,
        number=402,
    )

    first_grant = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    second_grant = create_grant(
        doctor_client,
        other_patient,
        hospital.id,
    )

    response = active_patients(
        doctor_client,
        hospital.id,
    )

    assert response.status_code == 200

    grant_ids = {
        item["grant_id"]
        for item in response.json()
    }

    assert grant_ids == {
        first_grant,
        second_grant,
    }

    counts = dashboard_counts(
        doctor_client,
        hospital.id,
    )

    assert counts["active_patient_access_grants"] == 2


def test_grant_response_does_not_expose_secrets(
    doctor_client,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    response = active_patients(
        doctor_client,
        hospital.id,
    )

    assert response.status_code == 200

    data = response.json()[0]

    forbidden_fields = {
        "patient_id",
        "doctor_id",
        "session_id",
        "dummy_aadhaar",
        "date_of_birth",
        "token_hash",
        "csrf_token_hash",
        "otp_hash",
    }

    assert not (
        forbidden_fields & set(data.keys())
    )

    assert patient.dummy_aadhaar not in response.text

    assert "no-store" in response.headers.get(
        "cache-control",
        "",
    )


# ============================================================
# INVALID VERIFICATION
# ============================================================

def test_wrong_dob_does_not_create_grant(
    doctor_client,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    response = verify_patient(
        doctor_client,
        patient,
        hospital.id,
        date_of_birth="1900-01-01",
    )

    assert response.status_code in (400, 401, 403)

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []


def test_unaffiliated_hospital_verification_denied(
    doctor_client,
    db_session,
    patient,
):

    hospital = create_hospital(
        db_session,
        number=402,
    )

    response = verify_patient(
        doctor_client,
        patient,
        hospital.id,
    )

    assert response.status_code == 403


# ============================================================
# HOSPITAL ISOLATION
# ============================================================

def test_grants_are_hospital_specific(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    doctor, hospital = doctor_context

    other_hospital = create_hospital(
        db_session,
        number=402,
    )

    create_affiliation(
        db_session,
        doctor,
        other_hospital,
    )

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    first = active_patients(
        doctor_client,
        hospital.id,
    )

    second = active_patients(
        doctor_client,
        other_hospital.id,
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert len(first.json()) == 1
    assert first.json()[0]["grant_id"] == grant_id
    assert second.json() == []

    counts = dashboard_counts(
        doctor_client,
        other_hospital.id,
    )

    assert counts["active_patient_access_grants"] == 0


def test_same_patient_verified_at_two_hospitals(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    doctor, hospital = doctor_context

    other_hospital = create_hospital(
        db_session,
        number=402,
    )

    create_affiliation(
        db_session,
        doctor,
        other_hospital,
    )

    first_grant = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    second_grant = create_grant(
        doctor_client,
        patient,
        other_hospital.id,
    )

    assert first_grant != second_grant

    first = active_patients(
        doctor_client,
        hospital.id,
    )

    second = active_patients(
        doctor_client,
        other_hospital.id,
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert len(first.json()) == 1
    assert len(second.json()) == 1

    assert first.json()[0]["grant_id"] == first_grant
    assert second.json()[0]["grant_id"] == second_grant


# ============================================================
# DOCTOR AND SESSION ISOLATION
# ============================================================

def test_other_doctor_cannot_use_grant(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    other_doctor = create_doctor(
        db_session,
        number=402,
    )

    create_affiliation(
        db_session,
        other_doctor,
        hospital,
    )

    authenticate_doctor(
        doctor_client,
        db_session,
        other_doctor,
    )

    response = doctor_client.get(
        f"{BASE}/grants/{grant_id}"
    )

    assert response.status_code == 403

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []


def test_new_session_cannot_use_previous_grant(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    doctor, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    authenticate_doctor(
        doctor_client,
        db_session,
        doctor,
    )

    response = doctor_client.get(
        f"{BASE}/grants/{grant_id}"
    )

    assert response.status_code == 403

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []


def test_other_doctor_cannot_revoke_grant(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    other_doctor = create_doctor(
        db_session,
        number=402,
    )

    create_affiliation(
        db_session,
        other_doctor,
        hospital,
    )

    authenticate_doctor(
        doctor_client,
        db_session,
        other_doctor,
    )

    response = doctor_client.post(
        f"{BASE}/grants/{grant_id}/revoke",
        headers=csrf_headers(doctor_client),
    )

    assert response.status_code in (403, 404)

    grant = db_session.get(
        PatientAccessGrant,
        grant_id,
    )

    assert grant.revoked_at is None


# ============================================================
# EXPIRATION AND REVOCATION
# ============================================================

def test_expired_grant_is_unavailable(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    grant = db_session.get(
        PatientAccessGrant,
        grant_id,
    )

    grant.created_at = (
        utc_now() - timedelta(minutes=40)
    )

    grant.expires_at = (
        utc_now() - timedelta(minutes=10)
    )

    db_session.flush()

    response = doctor_client.get(
        f"{BASE}/grants/{grant_id}"
    )

    assert response.status_code == 403

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []

    counts = dashboard_counts(
        doctor_client,
        hospital.id,
    )

    assert counts["active_patient_access_grants"] == 0


def test_revoked_grant_disappears_from_dashboard(
    doctor_client,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    response = doctor_client.post(
        f"{BASE}/grants/{grant_id}/revoke",
        headers=csrf_headers(doctor_client),
    )

    assert response.status_code in (200, 204)

    detail = doctor_client.get(
        f"{BASE}/grants/{grant_id}"
    )

    assert detail.status_code == 403

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []

    counts = dashboard_counts(
        doctor_client,
        hospital.id,
    )

    assert counts["active_patient_access_grants"] == 0


def test_reverification_replaces_previous_grant(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    first_grant = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    second_grant = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    assert first_grant != second_grant

    previous = db_session.get(
        PatientAccessGrant,
        first_grant,
    )

    assert previous.revoked_at is not None

    response = active_patients(
        doctor_client,
        hospital.id,
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert (
        response.json()[0]["grant_id"]
        == second_grant
    )


def test_revoke_all_removes_all_active_patients(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    other_patient = create_patient(
        db_session,
        number=402,
    )

    first_grant = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    second_grant = create_grant(
        doctor_client,
        other_patient,
        hospital.id,
    )

    response = doctor_client.post(
        f"{BASE}/grants/revoke-all",
        headers=csrf_headers(doctor_client),
    )

    assert response.status_code in (200, 204)

    for grant_id in (
        first_grant,
        second_grant,
    ):

        detail = doctor_client.get(
            f"{BASE}/grants/{grant_id}"
        )

        assert detail.status_code == 403

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 200
    assert result.json() == []


def test_logout_revokes_patient_grants(
    doctor_client,
    db_session,
    doctor_context,
    patient,
):

    _, hospital = doctor_context

    grant_id = create_grant(
        doctor_client,
        patient,
        hospital.id,
    )

    response = doctor_client.post(
        "/api/auth/logout",
        headers=csrf_headers(doctor_client),
    )

    assert response.status_code in (200, 204)

    grant = db_session.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.id == grant_id
        )
    )

    assert grant.revoked_at is not None

    result = active_patients(
        doctor_client,
        hospital.id,
    )

    assert result.status_code == 401
