
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import get_settings
from app.database.session import get_db
from app.services.session_service import create_session

from app.models import (
    HospitalVisit,
    MedicalRecord,
    VitalSign,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


settings = get_settings()

PATIENT_LIST_PATHS = [
    "/visits/recent",
    "/visits",
    "/medical-records",
    "/prescriptions",
    "/lab-reports",
    "/appointments",
    "/referrals",
    "/follow-ups",
    "/vital-signs",
    "/allergies",
    "/access-history",
]

PATIENT_DETAIL_PATHS = [
    "/visits/UNKNOWN",
    "/medical-records/UNKNOWN",
    "/prescriptions/UNKNOWN",
    "/lab-reports/UNKNOWN",
]

ALL_PATIENT_PATHS = [
    "/profile",
    "/dashboard",
    "/health-trends",
    *PATIENT_LIST_PATHS,
    *PATIENT_DETAIL_PATHS,
]


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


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


@pytest.fixture
def patient(db_session):
    return create_patient(db_session, number=101)


@pytest.fixture
def other_patient(db_session):
    return create_patient(db_session, number=102)


@pytest.fixture
def doctor_context(db_session):
    doctor = create_doctor(db_session, number=101)
    hospital = create_hospital(db_session, number=101)

    create_affiliation(db_session, doctor, hospital)

    return doctor, hospital


def authenticate_patient(client, db, patient):
    credentials = create_session(
        db,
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

    return credentials


@pytest.fixture
def patient_client(client, db_session, patient):
    authenticate_patient(client, db_session, patient)
    return client


@pytest.fixture
def doctor_client(client, db_session, doctor_context):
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


def create_visit(
    db,
    patient,
    doctor,
    hospital,
    number,
    status="completed",
):
    visit_date = utc_now() - timedelta(days=number)

    visit = HospitalVisit(
        visit_code=f"TESTVIS{number:06d}",
        patient_id=patient.id,
        doctor_id=doctor.id,
        hospital_id=hospital.id,
        visit_date=visit_date,
        visit_type="outpatient",
        chief_complaint=f"Fictional complaint {number}",
        status=status,
        completed_at=(
            visit_date + timedelta(minutes=30)
            if status == "completed"
            else None
        ),
        cancellation_reason=(
            "Fictional cancellation"
            if status == "cancelled"
            else None
        ),
    )

    db.add(visit)
    db.flush()

    return visit


def create_record(
    db,
    visit,
    doctor,
    number,
    status="finalized",
    archived=False,
):
    record = MedicalRecord(
        record_code=f"TESTREC{number:06d}",
        visit_id=visit.id,
        symptoms="Fictional symptoms",
        final_diagnosis="Fictional diagnosis",
        treatment_plan="Fictional treatment plan",
        status=status,
        version_number=1,
        finalized_at=(
            utc_now() if status != "draft" else None
        ),
        finalized_by_doctor_id=(
            doctor.id if status != "draft" else None
        ),
        is_archived=archived,
        archived_at=utc_now() if archived else None,
    )

    db.add(record)
    db.flush()

    return record


# ============================================================
# ENDPOINT REGISTRATION
# ============================================================

def test_all_patient_endpoints_registered():
    paths = app.openapi()["paths"]

    patient_paths = {
        path
        for path in paths
        if path.startswith("/api/patient/")
    }

    assert len(patient_paths) == 18


def test_patient_endpoints_are_read_only():
    paths = app.openapi()["paths"]

    for path, operations in paths.items():
        if path.startswith("/api/patient/"):
            assert "get" in operations

            for method in (
                "post", "put", "patch", "delete"
            ):
                assert method not in operations


# ============================================================
# AUTHENTICATION AND AUTHORIZATION
# ============================================================

@pytest.mark.parametrize("path", ALL_PATIENT_PATHS)
def test_anonymous_access_rejected(client, path):
    response = client.get(f"/api/patient{path}")

    assert response.status_code == 401


@pytest.mark.parametrize("path", ALL_PATIENT_PATHS)
def test_doctor_cannot_use_patient_portal(
    doctor_client,
    path,
):
    response = doctor_client.get(f"/api/patient{path}")

    assert response.status_code == 403


def test_invalid_session_cookie(client):
    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        "invalid-session-token",
    )

    response = client.get("/api/patient/profile")

    assert response.status_code == 401


def test_revoked_session_rejected(
    client,
    db_session,
    patient,
):
    credentials = authenticate_patient(
        client, db_session, patient
    )

    credentials.session.revoked_at = utc_now()
    db_session.flush()

    response = client.get("/api/patient/profile")

    assert response.status_code == 401


def test_expired_session_rejected(
    client,
    db_session,
    patient,
):
    credentials = authenticate_patient(
        client, db_session, patient
    )

    credentials.session.created_at = (
        utc_now() - timedelta(hours=25)
    )

    credentials.session.expires_at = (
        utc_now() - timedelta(hours=1)
    )

    db_session.flush()

    response = client.get("/api/patient/profile")

    assert response.status_code == 401


# ============================================================
# PROFILE AND DASHBOARD
# ============================================================

def test_patient_profile(patient_client, patient):
    response = patient_client.get("/api/patient/profile")

    assert response.status_code == 200

    data = response.json()

    assert data["patient_code"] == patient.patient_code
    assert data["full_name"] == patient.full_name
    assert data["age"] >= 0


def test_profile_masks_aadhaar(patient_client, patient):
    response = patient_client.get("/api/patient/profile")

    assert response.status_code == 200

    data = response.json()

    assert data["masked_aadhaar"].endswith(
        patient.dummy_aadhaar[-4:]
    )

    assert patient.dummy_aadhaar not in response.text
    assert "dummy_aadhaar" not in data


def test_profile_excludes_internal_identifiers(
    patient_client,
):
    response = patient_client.get("/api/patient/profile")

    assert response.status_code == 200

    data = response.json()

    for field in (
        "id",
        "token_hash",
        "csrf_token_hash",
        "password",
        "otp_hash",
    ):
        assert field not in data


def test_empty_dashboard(patient_client, patient):
    response = patient_client.get(
        "/api/patient/dashboard"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["patient_code"] == patient.patient_code
    assert data["data_status"] == "empty"
    assert data["recent_visits"] == []
    assert all(
        value == 0
        for value in data["counts"].values()
    )


def test_dashboard_counts_own_visits_only(
    patient_client,
    db_session,
    patient,
    other_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    create_visit(
        db_session, patient, doctor, hospital, 1
    )

    create_visit(
        db_session, other_patient, doctor, hospital, 2
    )

    response = patient_client.get(
        "/api/patient/dashboard"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["counts"]["hospital_visits"] == 1
    assert len(data["recent_visits"]) == 1
    assert data["data_status"] == "available"


# ============================================================
# EMPTY STATES AND RESPONSE HEADERS
# ============================================================

@pytest.mark.parametrize("path", PATIENT_LIST_PATHS)
def test_empty_patient_lists(patient_client, path):
    response = patient_client.get(f"/api/patient{path}")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("path", PATIENT_DETAIL_PATHS)
def test_unknown_record_returns_404(
    patient_client,
    path,
):
    response = patient_client.get(f"/api/patient{path}")

    assert response.status_code == 404


@pytest.mark.parametrize(
    "path",
    ["/profile", "/dashboard", "/health-trends"]
    + PATIENT_LIST_PATHS,
)
def test_sensitive_responses_are_not_cached(
    patient_client,
    path,
):
    response = patient_client.get(f"/api/patient{path}")

    assert response.status_code == 200

    assert "no-store" in response.headers.get(
        "cache-control", ""
    ).lower()


# ============================================================
# CROSS-PATIENT DATA ISOLATION
# ============================================================

def test_visit_list_excludes_other_patient(
    patient_client,
    db_session,
    patient,
    other_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    own = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    create_visit(
        db_session, other_patient, doctor, hospital, 2
    )

    response = patient_client.get("/api/patient/visits")

    assert response.status_code == 200

    codes = [
        row["visit_code"]
        for row in response.json()
    ]

    assert codes == [own.visit_code]


def test_own_visit_detail_accessible(
    patient_client,
    db_session,
    patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    response = patient_client.get(
        f"/api/patient/visits/{visit.visit_code}"
    )

    assert response.status_code == 200
    assert response.json()["visit_code"] == visit.visit_code


def test_other_patient_visit_detail_rejected(
    patient_client,
    db_session,
    other_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session, other_patient, doctor, hospital, 1
    )

    response = patient_client.get(
        f"/api/patient/visits/{visit.visit_code}"
    )

    assert response.status_code == 404


def test_patient_id_query_cannot_override_identity(
    patient_client,
    patient,
    other_patient,
):
    response = patient_client.get(
        "/api/patient/profile",
        params={"patient_id": other_patient.id},
    )

    assert response.status_code == 200

    assert (
        response.json()["patient_code"]
        == patient.patient_code
    )


def test_medical_records_exclude_other_patient(
    patient_client,
    db_session,
    patient,
    other_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    own_visit = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    other_visit = create_visit(
        db_session, other_patient, doctor, hospital, 2
    )

    own_record = create_record(
        db_session, own_visit, doctor, 1
    )

    other_record = create_record(
        db_session, other_visit, doctor, 2
    )

    response = patient_client.get(
        "/api/patient/medical-records"
    )

    assert response.status_code == 200

    codes = [
        row["record_code"]
        for row in response.json()
    ]

    assert codes == [own_record.record_code]

    response = patient_client.get(
        "/api/patient/medical-records/"
        f"{other_record.record_code}"
    )

    assert response.status_code == 404


# ============================================================
# CLINICAL RECORD VISIBILITY
# ============================================================

@pytest.mark.parametrize(
    "status,archived,visible",
    [
        ("finalized", False, True),
        ("amended", False, True),
        ("draft", False, False),
        ("finalized", True, False),
        ("amended", True, False),
    ],
)
def test_medical_record_visibility(
    patient_client,
    db_session,
    patient,
    doctor_context,
    status,
    archived,
    visible,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    record = create_record(
        db_session,
        visit,
        doctor,
        1,
        status=status,
        archived=archived,
    )

    response = patient_client.get(
        "/api/patient/medical-records"
    )

    assert response.status_code == 200

    codes = [
        row["record_code"]
        for row in response.json()
    ]

    assert (record.record_code in codes) == visible

    response = patient_client.get(
        "/api/patient/medical-records/"
        f"{record.record_code}"
    )

    assert response.status_code == (
        200 if visible else 404
    )


def test_cancelled_visit_hidden(
    patient_client,
    db_session,
    patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session,
        patient,
        doctor,
        hospital,
        1,
        status="cancelled",
    )

    response = patient_client.get("/api/patient/visits")

    assert response.status_code == 200
    assert response.json() == []

    response = patient_client.get(
        f"/api/patient/visits/{visit.visit_code}"
    )

    assert response.status_code == 404


# ============================================================
# PAGINATION
# ============================================================

PAGINATED_PATHS = [
    path
    for path in PATIENT_LIST_PATHS
    if path != "/visits/recent"
]


@pytest.mark.parametrize("path", PAGINATED_PATHS)
@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"offset": 100001},
        {"limit": 0},
        {"limit": 101},
    ],
)
def test_invalid_pagination(
    patient_client,
    path,
    params,
):
    response = patient_client.get(
        f"/api/patient{path}",
        params=params,
    )

    assert response.status_code == 422


def test_visit_pagination(
    patient_client,
    db_session,
    patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    for number in range(1, 6):
        create_visit(
            db_session,
            patient,
            doctor,
            hospital,
            number,
        )

    first = patient_client.get(
        "/api/patient/visits",
        params={"offset": 0, "limit": 2},
    )

    second = patient_client.get(
        "/api/patient/visits",
        params={"offset": 2, "limit": 2},
    )

    third = patient_client.get(
        "/api/patient/visits",
        params={"offset": 4, "limit": 2},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 200

    assert len(first.json()) == 2
    assert len(second.json()) == 2
    assert len(third.json()) == 1

    codes = [
        row["visit_code"]
        for response in (first, second, third)
        for row in response.json()
    ]

    assert len(set(codes)) == 5


# ============================================================
# VITAL SIGNS AND HEALTH TRENDS
# ============================================================

def test_empty_health_trends(patient_client):
    response = patient_client.get(
        "/api/patient/health-trends"
    )

    assert response.status_code == 200

    assert response.json() == {
        "measurement_count": 0,
        "points": [],
    }


@pytest.mark.parametrize("limit", [0, 501])
def test_invalid_health_trend_limit(
    patient_client,
    limit,
):
    response = patient_client.get(
        "/api/patient/health-trends",
        params={"limit": limit},
    )

    assert response.status_code == 422


def test_missing_measurements_remain_null(
    patient_client,
    db_session,
    patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    vital = VitalSign(
        visit_id=visit.id,
        measured_by_doctor_id=doctor.id,
        measured_at=visit.visit_date,
        height_cm=None,
        weight_kg=None,
        temperature_c=None,
        pulse_rate=75,
    )

    db_session.add(vital)
    db_session.flush()

    response = patient_client.get(
        "/api/patient/vital-signs"
    )

    assert response.status_code == 200

    data = response.json()[0]

    assert data["height_cm"] is None
    assert data["weight_kg"] is None
    assert data["temperature_c"] is None
    assert data["bmi"] is None
    assert data["pulse_rate"] == 75


def test_bmi_calculation(
    patient_client,
    db_session,
    patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    visit = create_visit(
        db_session, patient, doctor, hospital, 1
    )

    vital = VitalSign(
        visit_id=visit.id,
        measured_by_doctor_id=doctor.id,
        measured_at=visit.visit_date,
        height_cm=170,
        weight_kg=70,
    )

    db_session.add(vital)
    db_session.flush()

    response = patient_client.get(
        "/api/patient/vital-signs"
    )

    assert response.status_code == 200

    assert response.json()[0]["bmi"] == pytest.approx(
        24.22, abs=0.01
    )


def test_health_trends_are_chronological_and_isolated(
    patient_client,
    db_session,
    patient,
    other_patient,
    doctor_context,
):
    doctor, hospital = doctor_context

    for number in range(1, 4):
        visit = create_visit(
            db_session,
            patient,
            doctor,
            hospital,
            number,
        )

        db_session.add(
            VitalSign(
                visit_id=visit.id,
                measured_by_doctor_id=doctor.id,
                measured_at=visit.visit_date,
                weight_kg=70 + number,
            )
        )

    other_visit = create_visit(
        db_session,
        other_patient,
        doctor,
        hospital,
        4,
    )

    db_session.add(
        VitalSign(
            visit_id=other_visit.id,
            measured_by_doctor_id=doctor.id,
            measured_at=other_visit.visit_date,
            weight_kg=99,
        )
    )

    db_session.flush()

    response = patient_client.get(
        "/api/patient/health-trends"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["measurement_count"] == 3

    points = data["points"]

    dates = [
        point["measured_at"]
        for point in points
    ]

    assert dates == sorted(dates)

    assert all(
        point["weight_kg"] != 99
        for point in points
    )


# ============================================================
# READ-ONLY ENFORCEMENT
# ============================================================

@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "PATCH", "DELETE"],
)
@pytest.mark.parametrize(
    "path",
    [
        "/profile",
        "/visits",
        "/medical-records",
        "/prescriptions",
        "/lab-reports",
    ],
)
def test_patient_write_methods_not_available(
    patient_client,
    method,
    path,
):
    response = patient_client.request(
        method,
        f"/api/patient{path}",
    )

    assert response.status_code == 405
