
from datetime import timedelta

import pytest

from sqlalchemy import select

from app.main import app

from app.database.mixins import utc_now

from app.models import (
    AuditLog,
    PatientAccessGrant,
)

from app.services.session_service import create_session

from tests.test_doctor_dashboard_api import (
    client,
    doctor_context,
    doctor_client,
    settings,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_patient_portal_api import (
    create_visit,
    create_record,
)


BASE = "/api/doctor/patient-workspace"

ACCESS_BASE = "/api/auth/doctor/patient-access"


LIST_ENDPOINTS = [
    "visits",
    "medical-records",
    "prescriptions",
    "lab-reports",
    "appointments",
    "referrals",
    "follow-ups",
    "vital-signs",
    "allergies",
]


ALL_ENDPOINTS = [
    "overview",
    "profile",
    "visits",
    "visits/UNKNOWN",
    "medical-records",
    "medical-records/UNKNOWN",
    "prescriptions",
    "prescriptions/UNKNOWN",
    "lab-reports",
    "lab-reports/UNKNOWN",
    "appointments",
    "referrals",
    "follow-ups",
    "vital-signs",
    "health-trends",
    "allergies",
    "timeline",
]


# ==================================================
# 1. FIXTURES
# ==================================================


@pytest.fixture
def workspace_patient(db_session):
    return create_patient(
        db_session,
        number=501,
    )


@pytest.fixture
def other_patient(db_session):
    return create_patient(
        db_session,
        number=502,
    )


def csrf_headers(client):
    return {
        settings.CSRF_HEADER_NAME:
            client.cookies.get(
                settings.CSRF_COOKIE_NAME
            )
    }


@pytest.fixture
def workspace_grant(
    doctor_client,
    doctor_context,
    workspace_patient,
):
    doctor, hospital = doctor_context

    response = doctor_client.post(
        f"{ACCESS_BASE}/dob",
        json={
            "dummy_aadhaar":
                workspace_patient.dummy_aadhaar,
            "date_of_birth":
                workspace_patient.date_of_birth.isoformat(),
            "hospital_id": hospital.id,
            "access_reason":
                "Fictional continuity consultation",
        },
        headers=csrf_headers(doctor_client),
    )

    assert response.status_code == 200, response.text

    return response.json()["grant_id"]


@pytest.fixture
def populated_workspace(
    db_session,
    doctor_context,
    workspace_patient,
    other_patient,
):
    doctor, hospital = doctor_context

    external_doctor = create_doctor(
        db_session,
        number=502,
    )

    external_hospital = create_hospital(
        db_session,
        number=502,
    )

    create_affiliation(
        db_session,
        external_doctor,
        external_hospital,
    )

    local_visit = create_visit(
        db_session,
        workspace_patient,
        doctor,
        hospital,
        501,
    )

    external_visit = create_visit(
        db_session,
        workspace_patient,
        external_doctor,
        external_hospital,
        502,
    )

    foreign_visit = create_visit(
        db_session,
        other_patient,
        doctor,
        hospital,
        503,
    )

    local_record = create_record(
        db_session,
        local_visit,
        doctor,
        501,
    )

    external_record = create_record(
        db_session,
        external_visit,
        external_doctor,
        502,
    )

    foreign_record = create_record(
        db_session,
        foreign_visit,
        doctor,
        503,
    )

    db_session.flush()

    return {
        "local_visit": local_visit,
        "external_visit": external_visit,
        "foreign_visit": foreign_visit,
        "local_record": local_record,
        "external_record": external_record,
        "foreign_record": foreign_record,
        "local_hospital": hospital,
        "external_hospital": external_hospital,
    }


# ==================================================
# 2. ANONYMOUS AUTHORIZATION
# ==================================================


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_anonymous_workspace_access_denied(
    client,
    endpoint,
):
    response = client.get(
        f"{BASE}/1/{endpoint}"
    )

    assert response.status_code == 401


# ==================================================
# 3. PATIENT ROLE AUTHORIZATION
# ==================================================


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_patient_role_workspace_access_denied(
    client,
    db_session,
    workspace_patient,
    endpoint,
):
    credentials = create_session(
        db_session,
        role="patient",
        patient_id=workspace_patient.id,
    )

    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )

    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )

    response = client.get(
        f"{BASE}/1/{endpoint}"
    )

    assert response.status_code == 403


# ==================================================
# 4. INVALID ACCESS GRANTS
# ==================================================


@pytest.mark.parametrize("endpoint", ALL_ENDPOINTS)
def test_missing_workspace_grant_denied(
    doctor_client,
    endpoint,
):
    response = doctor_client.get(
        f"{BASE}/9223372036854775807/{endpoint}"
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "grant_state",
    ["expired", "revoked"],
)
def test_inactive_workspace_grant_denied(
    doctor_client,
    db_session,
    workspace_grant,
    grant_state,
):
    grant = db_session.get(
        PatientAccessGrant,
        workspace_grant,
    )

    now = utc_now().replace(microsecond=0)

    if grant_state == "expired":
        grant.created_at = now - timedelta(minutes=40)
        grant.expires_at = now - timedelta(minutes=10)

    else:
        grant.revoked_at = now
        grant.revocation_reason = "Test revocation"

    db_session.flush()

    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/overview"
    )

    assert response.status_code == 403


# ==================================================
# 5. EMPTY PATIENT WORKSPACE
# ==================================================


@pytest.mark.parametrize("endpoint", LIST_ENDPOINTS)
def test_empty_workspace_lists(
    doctor_client,
    workspace_grant,
    endpoint,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/{endpoint}"
    )

    assert response.status_code == 200, response.text
    assert response.json() == []


def test_empty_workspace_overview(
    doctor_client,
    workspace_grant,
    workspace_patient,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/overview"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert (
        data["patient"]["patient_code"]
        == workspace_patient.patient_code
    )

    assert data["access"]["grant_id"] == workspace_grant

    assert data["access"]["access_mode"] == "read_only"

    assert data["hospitals_visited"] == 0

    assert data["data_status"] == "empty"

    assert all(
        value == 0
        for value in data["counts"].values()
    )


def test_empty_workspace_health_trends(
    doctor_client,
    workspace_grant,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/health-trends"
    )

    assert response.status_code == 200, response.text

    assert response.json() == {
        "measurement_count": 0,
        "points": [],
    }


def test_empty_workspace_timeline(
    doctor_client,
    workspace_grant,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/timeline"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["events"] == []
    assert data["returned_count"] == 0
    assert data["has_more"] is False


# ==================================================
# 6. PATIENT PROFILE AND PRIVACY
# ==================================================


def test_workspace_profile(
    doctor_client,
    workspace_grant,
    workspace_patient,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/profile"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["patient_code"] == (
        workspace_patient.patient_code
    )

    assert data["full_name"] == (
        workspace_patient.full_name
    )

    assert data["masked_aadhaar"] == (
        f"XXXX-XXXX-{workspace_patient.dummy_aadhaar[-4:]}"
    )


def test_workspace_does_not_expose_credentials(
    doctor_client,
    workspace_grant,
    workspace_patient,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/overview"
    )

    assert response.status_code == 200

    assert workspace_patient.dummy_aadhaar not in (
        response.text
    )

    for forbidden in (
        '"dummy_aadhaar"',
        '"token_hash"',
        '"csrf_token_hash"',
        '"otp_hash"',
        '"session_token"',
    ):
        assert forbidden not in response.text


def test_workspace_no_store(
    doctor_client,
    workspace_grant,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/profile"
    )

    assert response.status_code == 200

    assert (
        response.headers["cache-control"]
        == "no-store"
    )


# ==================================================
# 7. CROSS-HOSPITAL CONTINUITY
# ==================================================


def test_workspace_cross_hospital_visits(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/visits"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert len(data) == 2

    assert {
        row["visit_code"]
        for row in data
    } == {
        populated_workspace["local_visit"].visit_code,
        populated_workspace["external_visit"].visit_code,
    }


def test_workspace_cross_hospital_records(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/medical-records"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert len(data) == 2

    assert {
        row["record_code"]
        for row in data
    } == {
        populated_workspace["local_record"].record_code,
        populated_workspace["external_record"].record_code,
    }


def test_workspace_external_hospital_record_detail(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    record = populated_workspace["external_record"]

    response = doctor_client.get(
        f"{BASE}/{workspace_grant}"
        f"/medical-records/{record.record_code}"
    )

    assert response.status_code == 200, response.text

    assert response.json()["hospital_name"] == (
        populated_workspace["external_hospital"].name
    )


def test_workspace_hospital_count(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/overview"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["hospitals_visited"] == 2

    assert data["counts"]["hospital_visits"] == 2

    assert data["counts"]["medical_records"] == 2


# ==================================================
# 8. CROSS-PATIENT ISOLATION
# ==================================================


def test_other_patient_visit_denied(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    visit = populated_workspace["foreign_visit"]

    response = doctor_client.get(
        f"{BASE}/{workspace_grant}"
        f"/visits/{visit.visit_code}"
    )

    assert response.status_code == 404


def test_other_patient_record_denied(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    record = populated_workspace["foreign_record"]

    response = doctor_client.get(
        f"{BASE}/{workspace_grant}"
        f"/medical-records/{record.record_code}"
    )

    assert response.status_code == 404


def test_patient_id_query_cannot_override_grant(
    doctor_client,
    workspace_grant,
    populated_workspace,
    other_patient,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/visits",
        params={
            "patient_id": other_patient.id,
        },
    )

    assert response.status_code == 200

    assert {
        row["visit_code"]
        for row in response.json()
    } == {
        populated_workspace["local_visit"].visit_code,
        populated_workspace["external_visit"].visit_code,
    }


# ==================================================
# 9. MEDICAL TIMELINE
# ==================================================


def test_populated_workspace_timeline(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/timeline"
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["returned_count"] == 4

    assert data["has_more"] is False

    assert {
        event["event_type"]
        for event in data["events"]
    } == {
        "hospital_visit",
        "medical_record",
    }

    assert {
        event["hospital_name"]
        for event in data["events"]
    } == {
        populated_workspace["local_hospital"].name,
        populated_workspace["external_hospital"].name,
    }

    assert (
        populated_workspace["foreign_visit"].visit_code
        not in response.text
    )

    assert (
        populated_workspace["foreign_record"].record_code
        not in response.text
    )


def test_timeline_order(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/timeline"
    )

    assert response.status_code == 200

    timestamps = [
        event["occurred_at"]
        for event in response.json()["events"]
    ]

    assert timestamps == sorted(
        timestamps,
        reverse=True,
    )


def test_timeline_pagination(
    doctor_client,
    workspace_grant,
    populated_workspace,
):
    url = f"{BASE}/{workspace_grant}/timeline"

    first = doctor_client.get(
        url,
        params={"offset": 0, "limit": 2},
    )

    second = doctor_client.get(
        url,
        params={"offset": 2, "limit": 2},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    first_data = first.json()
    second_data = second.json()

    assert first_data["returned_count"] == 2
    assert second_data["returned_count"] == 2

    assert first_data["has_more"] is True
    assert second_data["has_more"] is False

    first_codes = {
        event["event_code"]
        for event in first_data["events"]
    }

    second_codes = {
        event["event_code"]
        for event in second_data["events"]
    }

    assert first_codes.isdisjoint(second_codes)


# ==================================================
# 10. PAGINATION VALIDATION
# ==================================================


@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"offset": 100001},
        {"limit": 0},
        {"limit": 101},
    ],
)
def test_workspace_invalid_pagination(
    doctor_client,
    workspace_grant,
    params,
):
    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/visits",
        params=params,
    )

    assert response.status_code == 422


# ==================================================
# 11. AUDIT LOGGING
# ==================================================


def test_workspace_successful_access_audited(
    doctor_client,
    db_session,
    workspace_grant,
    workspace_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    response = doctor_client.get(
        f"{BASE}/{workspace_grant}/medical-records"
    )

    assert response.status_code == 200, response.text

    log = db_session.scalar(
        select(AuditLog)
        .where(
            AuditLog.action == "medical_record_viewed",
            AuditLog.resource_type == "medical_record",
            AuditLog.access_grant_id == workspace_grant,
            AuditLog.outcome == "success",
        )
        .order_by(AuditLog.id.desc())
        .limit(1)
    )

    assert log is not None

    assert log.actor_doctor_id == doctor.id

    assert log.target_patient_id == workspace_patient.id

    assert log.hospital_id == hospital.id


# ==================================================
# 12. READ-ONLY WORKSPACE
# ==================================================


@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "PATCH", "DELETE"],
)
def test_workspace_write_methods_not_supported(
    doctor_client,
    workspace_grant,
    method,
):
    response = doctor_client.request(
        method,
        f"{BASE}/{workspace_grant}/medical-records",
    )

    assert response.status_code == 405


def test_workspace_endpoints_registered():
    paths = app.openapi()["paths"]

    workspace_paths = {
        path: operations
        for path, operations in paths.items()
        if path.startswith(
            "/api/doctor/patient-workspace/"
        )
    }

    assert len(workspace_paths) == 17

    assert all(
        set(operations) == {"get"}
        for operations in workspace_paths.values()
    )
