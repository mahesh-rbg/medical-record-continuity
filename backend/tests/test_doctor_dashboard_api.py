
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import get_settings
from app.database.session import get_db

from app.services.session_service import (
    create_session,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_patient_portal_api import (
    create_visit,
)


settings = get_settings()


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
        app.dependency_overrides.pop(
            get_db,
            None,
        )


@pytest.fixture
def doctor_context(db_session):

    doctor = create_doctor(
        db_session,
        number=201,
    )

    hospital = create_hospital(
        db_session,
        number=201,
    )

    create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    return doctor, hospital


@pytest.fixture
def doctor_client(
    client,
    db_session,
    doctor_context,
):
    doctor, _ = doctor_context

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

    return client


DOCTOR_PATHS = [
    "/profile",
    "/hospitals",
    "/hospitals/1/dashboard",
    "/hospitals/1/active-patients",
]


@pytest.mark.parametrize(
    "path",
    DOCTOR_PATHS,
)
def test_anonymous_doctor_access_rejected(
    client,
    path,
):
    response = client.get(
        f"/api/doctor{path}"
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "path",
    DOCTOR_PATHS,
)
def test_patient_cannot_access_doctor_portal(
    client,
    db_session,
    path,
):
    patient = create_patient(
        db_session,
        number=201,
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

    response = client.get(
        f"/api/doctor{path}"
    )

    assert response.status_code == 403


def test_doctor_profile(
    doctor_client,
    doctor_context,
):
    doctor, _ = doctor_context

    response = doctor_client.get(
        "/api/doctor/profile"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["doctor_code"] == doctor.doctor_code
    assert data["full_name"] == doctor.full_name
    assert data["is_verified"] is True

    assert "id" not in data
    assert "token_hash" not in data

    assert "no-store" in response.headers.get(
        "cache-control",
        "",
    )


def test_only_authorized_hospitals_returned(
    doctor_client,
    db_session,
    doctor_context,
):
    _, hospital = doctor_context

    create_hospital(
        db_session,
        number=202,
    )

    response = doctor_client.get(
        "/api/doctor/hospitals"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1

    assert (
        data[0]["hospital_id"]
        == hospital.id
    )


@pytest.mark.parametrize(
    "endpoint",
    ["dashboard", "active-patients"],
)
def test_unauthorized_hospital_rejected(
    doctor_client,
    db_session,
    endpoint,
):
    hospital = create_hospital(
        db_session,
        number=202,
    )

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/{endpoint}"
    )

    assert response.status_code == 403


def test_empty_doctor_dashboard(
    doctor_client,
    doctor_context,
):
    doctor, hospital = doctor_context

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/dashboard"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["doctor_code"] == doctor.doctor_code

    assert (
        data["hospital"]["hospital_id"]
        == hospital.id
    )

    assert len(data["counts"]) == 9

    assert all(
        value == 0
        for value in data["counts"].values()
    )


def test_dashboard_excludes_other_doctors_visits(
    doctor_client,
    db_session,
    doctor_context,
):
    doctor, hospital = doctor_context

    patient = create_patient(
        db_session,
        number=201,
    )

    other_doctor = create_doctor(
        db_session,
        number=202,
    )

    create_affiliation(
        db_session,
        other_doctor,
        hospital,
    )

    create_visit(
        db_session,
        patient,
        doctor,
        hospital,
        201,
    )

    create_visit(
        db_session,
        patient,
        other_doctor,
        hospital,
        202,
    )

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/dashboard"
    )

    assert response.status_code == 200

    counts = response.json()["counts"]

    assert counts["total_visits"] == 1
    assert counts["completed_visits"] == 1


def test_dashboard_excludes_other_hospital_visits(
    doctor_client,
    db_session,
    doctor_context,
):
    doctor, hospital = doctor_context

    patient = create_patient(
        db_session,
        number=201,
    )

    other_hospital = create_hospital(
        db_session,
        number=202,
    )

    create_affiliation(
        db_session,
        doctor,
        other_hospital,
    )

    create_visit(
        db_session,
        patient,
        doctor,
        hospital,
        201,
    )

    create_visit(
        db_session,
        patient,
        doctor,
        other_hospital,
        202,
    )

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/dashboard"
    )

    assert response.status_code == 200

    assert (
        response.json()["counts"]["total_visits"]
        == 1
    )


def test_cancelled_visits_excluded(
    doctor_client,
    db_session,
    doctor_context,
):
    doctor, hospital = doctor_context

    patient = create_patient(
        db_session,
        number=201,
    )

    create_visit(
        db_session,
        patient,
        doctor,
        hospital,
        201,
        status="cancelled",
    )

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/dashboard"
    )

    assert response.status_code == 200

    assert (
        response.json()["counts"]["total_visits"]
        == 0
    )


def test_no_active_patients_without_grants(
    doctor_client,
    db_session,
    doctor_context,
):
    _, hospital = doctor_context

    create_patient(
        db_session,
        number=201,
    )

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/active-patients"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_inactive_affiliation_denied(
    doctor_client,
    db_session,
    doctor_context,
):
    from sqlalchemy import select

    from app.models import DoctorHospital

    doctor, hospital = doctor_context

    other_hospital = create_hospital(
        db_session,
        number=202,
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

    response = doctor_client.get(
        f"/api/doctor/hospitals/"
        f"{hospital.id}/dashboard"
    )

    assert response.status_code == 403



def test_doctor_dashboard_endpoints_registered():

    paths = app.openapi()["paths"]

    expected_dashboard_paths = {
        "/api/doctor/profile",
        "/api/doctor/hospitals",
        "/api/doctor/hospitals/{hospital_id}/dashboard",
        "/api/doctor/hospitals/{hospital_id}/active-patients",
    }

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

    for path in expected_dashboard_paths:

        assert path in paths, (
            f"Missing doctor dashboard endpoint: {path}"
        )

        registered_methods = (
            set(paths[path].keys()) & http_methods
        )

        assert registered_methods == {"get"}, (
            f"Unexpected HTTP methods for {path}: "
            f"{registered_methods}"
        )
