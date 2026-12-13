
from datetime import date, timedelta

import pytest

from sqlalchemy import func, select

from app.models import (
    Patient,
    AuditLog,
    PatientAccessGrant,
    DoctorHospital,
)

from app.services.session_service import (
    create_session,
)

from tests.test_identity_models import (
    create_patient,
    create_hospital,
    create_affiliation,
)

from tests.test_doctor_dashboard_api import (
    client,
    doctor_context,
    doctor_client,
    settings,
)


@pytest.fixture
def registration_data():

    return {
        "dummy_aadhaar": "000000009901",
        "full_name": "Fictional Registration Patient",
        "date_of_birth": "2000-01-15",
        "gender": "Female",
        "blood_group": "O+",
        "phone_number": "0000000000",
        "email": "registration@example.test",
        "address": "Fictional Address",
        "city": "Hyderabad",
        "state": "Telangana",
        "postal_code": "500001",
        "emergency_contact_name": "Demo Contact",
        "emergency_contact_phone": "0000000000",
    }


def registration_url(hospital_id):

    return (
        f"/api/doctor/hospitals/"
        f"{hospital_id}/patients/register"
    )


def csrf_headers(client):

    return {
        settings.CSRF_HEADER_NAME:
            client.cookies.get(
                settings.CSRF_COOKIE_NAME
            )
    }


def submit_registration(
    client,
    hospital_id,
    data,
):

    return client.post(
        registration_url(hospital_id),
        json=data,
        headers=csrf_headers(client),
    )


# ============================================================
# SUCCESSFUL REGISTRATION
# ============================================================

def test_patient_registration_success(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["patient_code"].startswith("PAT")
    assert len(data["patient_code"]) == 19

    assert (
        data["full_name"]
        == registration_data["full_name"]
    )

    assert data["hospital_id"] == hospital.id
    assert data["access_granted"] is False

    patient = db_session.scalar(
        select(Patient).where(
            Patient.patient_code
            == data["patient_code"]
        )
    )

    assert patient is not None
    assert patient.is_active is True

    assert (
        patient.dummy_aadhaar
        == registration_data["dummy_aadhaar"]
    )

    assert patient.date_of_birth == date(
        2000, 1, 15
    )

    assert patient.blood_group == "O+"


def test_minimum_required_fields(
    doctor_client,
    db_session,
    doctor_context,
):

    _, hospital = doctor_context

    response = submit_registration(
        doctor_client,
        hospital.id,
        {
            "dummy_aadhaar": "000000009902",
            "full_name": "Minimal Demo Patient",
            "date_of_birth": "2001-02-15",
        },
    )

    assert response.status_code == 201

    patient = db_session.scalar(
        select(Patient).where(
            Patient.patient_code
            == response.json()["patient_code"]
        )
    )

    assert patient.blood_group is None
    assert patient.gender is None
    assert patient.phone_number is None
    assert patient.email is None


def test_patient_codes_are_unique(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    first = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    registration_data["dummy_aadhaar"] = (
        "000000009903"
    )

    second = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert (
        first.json()["patient_code"]
        != second.json()["patient_code"]
    )


# ============================================================
# AUTHENTICATION AND HOSPITAL AUTHORIZATION
# ============================================================

def test_anonymous_registration_denied(
    client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = client.post(
        registration_url(hospital.id),
        json=registration_data,
    )

    assert response.status_code == 401


def test_patient_role_registration_denied(
    client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    patient = create_patient(
        db_session,
        number=301,
    )

    credentials = create_session(
        db_session,
        role="patient",
        patient_id=patient.id,
    )

    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )

    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )

    response = submit_registration(
        client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 403


def test_unauthorized_hospital_denied(
    doctor_client,
    db_session,
    registration_data,
):

    hospital = create_hospital(
        db_session,
        number=302,
    )

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 403

    assert db_session.scalar(
        select(Patient.id).where(
            Patient.dummy_aadhaar
            == registration_data["dummy_aadhaar"]
        )
    ) is None


def test_inactive_affiliation_denied(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    doctor, hospital = doctor_context

    other_hospital = create_hospital(
        db_session,
        number=302,
    )

    create_affiliation(
        db_session,
        doctor,
        other_hospital,
    )

    affiliation = db_session.scalar(
        select(DoctorHospital).where(
            DoctorHospital.doctor_id == doctor.id,
            DoctorHospital.hospital_id == hospital.id,
        )
    )

    affiliation.is_active = False
    db_session.flush()

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 403


# ============================================================
# CSRF PROTECTION
# ============================================================

def test_missing_csrf_header_denied(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = doctor_client.post(
        registration_url(hospital.id),
        json=registration_data,
    )

    assert response.status_code == 403


def test_invalid_csrf_header_denied(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = doctor_client.post(
        registration_url(hospital.id),
        json=registration_data,
        headers={
            settings.CSRF_HEADER_NAME:
                "invalid-csrf-token"
        },
    )

    assert response.status_code == 403


def test_missing_csrf_cookie_denied(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    headers = csrf_headers(doctor_client)

    doctor_client.cookies.delete(
        settings.CSRF_COOKIE_NAME
    )

    response = doctor_client.post(
        registration_url(hospital.id),
        json=registration_data,
        headers=headers,
    )

    assert response.status_code == 403


# ============================================================
# DUPLICATE REGISTRATION
# ============================================================

def test_duplicate_aadhaar_rejected(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    first = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert first.status_code == 201

    second = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert second.status_code == 409

    count = db_session.scalar(
        select(func.count(Patient.id)).where(
            Patient.dummy_aadhaar
            == registration_data["dummy_aadhaar"]
        )
    )

    assert count == 1


def test_duplicate_does_not_modify_patient(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    original_name = registration_data["full_name"]

    first = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert first.status_code == 201

    registration_data["full_name"] = (
        "Different Fictional Name"
    )

    second = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert second.status_code == 409

    patient = db_session.scalar(
        select(Patient).where(
            Patient.dummy_aadhaar
            == registration_data["dummy_aadhaar"]
        )
    )

    assert patient.full_name == original_name


def test_inactive_patient_cannot_be_reregistered(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    patient = create_patient(
        db_session,
        number=301,
        aadhaar=registration_data["dummy_aadhaar"],
    )

    patient.is_active = False
    db_session.flush()

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 409


# ============================================================
# INPUT VALIDATION
# ============================================================

@pytest.mark.parametrize(
    "field,value",
    [
        ("dummy_aadhaar", "123456789012"),
        ("dummy_aadhaar", "00001234567"),
        ("dummy_aadhaar", "0000ABCDEFGH"),
        ("dummy_aadhaar", 123456789012),
        ("full_name", ""),
        ("full_name", " "),
        ("full_name", "A" * 151),
        ("date_of_birth", "invalid-date"),
        ("date_of_birth", "1800-01-01"),
        ("gender", "Invalid"),
        ("blood_group", "Z+"),
        ("phone_number", "12345"),
        ("phone_number", "abcdefghij"),
        ("email", "patient@gmail.com"),
        ("email", "invalid-email"),
        ("postal_code", "ABCDE"),
        ("postal_code", "123"),
        ("emergency_contact_phone", "123"),
        ("address", "A" * 501),
    ],
)
def test_invalid_registration_data(
    doctor_client,
    doctor_context,
    registration_data,
    field,
    value,
):

    _, hospital = doctor_context

    registration_data[field] = value

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field",
    [
        "dummy_aadhaar",
        "full_name",
        "date_of_birth",
    ],
)
def test_required_field_missing(
    doctor_client,
    doctor_context,
    registration_data,
    field,
):

    _, hospital = doctor_context

    registration_data.pop(field)

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 422


def test_future_birth_date_rejected(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    registration_data["date_of_birth"] = (
        date.today() + timedelta(days=2)
    ).isoformat()

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field,value",
    [
        ("patient_code", "CUSTOMPATIENT"),
        ("is_active", False),
        ("id", 999),
        ("doctor_id", 999),
        ("hospital_id", 999),
        ("access_granted", True),
    ],
)
def test_unexpected_fields_rejected(
    doctor_client,
    doctor_context,
    registration_data,
    field,
    value,
):

    _, hospital = doctor_context

    registration_data[field] = value

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 422


# ============================================================
# PRIVACY AND AUDIT LOGGING
# ============================================================

def test_registration_masks_aadhaar(
    doctor_client,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 201

    assert (
        response.json()["masked_aadhaar"]
        == "XXXX-XXXX-9901"
    )

    assert (
        registration_data["dummy_aadhaar"]
        not in response.text
    )

    assert "dummy_aadhaar" not in response.json()
    assert "id" not in response.json()

    assert "no-store" in response.headers.get(
        "cache-control",
        "",
    )


def test_registration_creates_audit_log(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    doctor, hospital = doctor_context

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 201

    patient = db_session.scalar(
        select(Patient).where(
            Patient.patient_code
            == response.json()["patient_code"]
        )
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "patient_registered",
            AuditLog.target_patient_id == patient.id,
        )
    )

    assert audit is not None
    assert audit.actor_type == "doctor"
    assert audit.actor_doctor_id == doctor.id
    assert audit.hospital_id == hospital.id
    assert audit.outcome == "success"
    assert audit.session_id is not None


def test_registration_does_not_grant_access(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
):

    _, hospital = doctor_context

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 201
    assert response.json()["access_granted"] is False

    patient = db_session.scalar(
        select(Patient).where(
            Patient.patient_code
            == response.json()["patient_code"]
        )
    )

    count = db_session.scalar(
        select(func.count(PatientAccessGrant.id))
        .where(
            PatientAccessGrant.patient_id == patient.id
        )
    )

    assert count == 0

    active_patients = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/active-patients"
    )

    assert active_patients.status_code == 200
    assert active_patients.json() == []


def test_audit_failure_rolls_back_registration(
    doctor_client,
    db_session,
    doctor_context,
    registration_data,
    monkeypatch,
):

    _, hospital = doctor_context

    def fail_audit(*args, **kwargs):
        raise RuntimeError(
            "Simulated audit failure"
        )

    monkeypatch.setattr(
        "app.services.patient_registration_service"
        ".create_audit_log",
        fail_audit,
    )

    response = submit_registration(
        doctor_client,
        hospital.id,
        registration_data,
    )

    assert response.status_code == 500

    patient = db_session.scalar(
        select(Patient.id).where(
            Patient.dummy_aadhaar
            == registration_data["dummy_aadhaar"]
        )
    )

    assert patient is None


def test_patient_registration_endpoint_registered():

    from app.main import app

    paths = app.openapi()["paths"]

    path = (
        "/api/doctor/hospitals/"
        "{hospital_id}/patients/register"
    )

    assert path in paths

    http_methods = {
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
        "trace",
    }

    registered_methods = (
        set(paths[path].keys()) & http_methods
    )

    assert registered_methods == {"post"}

    assert "201" in paths[path]["post"]["responses"]
