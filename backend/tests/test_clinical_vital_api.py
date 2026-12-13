
from datetime import timedelta

import pytest

from sqlalchemy import select, func

from app.core.config import settings
from app.database.mixins import utc_now

from app.models import (
    AuditLog,
    HospitalVisit,
    VitalSign,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


@pytest.fixture
def vital_url(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    return (
        f"{base_url}/"
        f"{visit['visit_code']}/vital-signs"
    )


def record_vital(
    client,
    url,
    payload=None,
):

    if payload is None:
        payload = {
            "pulse_rate": 75,
        }

    response = client.post(
        url,
        json=payload,
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


# ==========================================
# Measurement creation
# ==========================================


def test_record_all_measurements(
    clinical_client,
    clinical_context,
    vital_url,
    db_session,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {
            "height_cm": 175,
            "weight_kg": 70,
            "temperature_c": 37.2,
            "systolic_bp": 120,
            "diastolic_bp": 80,
            "pulse_rate": 75,
            "spo2_percent": 98,
            "respiratory_rate": 16,
            "blood_glucose_mg_dl": 95,
            "pain_score": 2,
            "notes": "Fictional measurements",
        },
    )

    assert result["height_cm"] == 175
    assert result["weight_kg"] == 70
    assert result["temperature_c"] == 37.2
    assert result["systolic_bp"] == 120
    assert result["diastolic_bp"] == 80
    assert result["pulse_rate"] == 75
    assert result["spo2_percent"] == 98
    assert result["respiratory_rate"] == 16
    assert result["blood_glucose_mg_dl"] == 95
    assert result["pain_score"] == 2

    assert result["bmi"] == pytest.approx(
        22.86
    )

    assert result[
        "measured_by_doctor_code"
    ] == clinical_context[
        "doctor"
    ].doctor_code

    vital = db_session.get(
        VitalSign,
        result["vital_id"],
    )

    assert vital is not None

    assert vital.measured_by_doctor_id == (
        clinical_context["doctor"].id
    )


def test_missing_measurements_remain_null(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 80},
    )

    assert result["pulse_rate"] == 80
    assert result["height_cm"] is None
    assert result["weight_kg"] is None
    assert result["temperature_c"] is None
    assert result["systolic_bp"] is None
    assert result["diastolic_bp"] is None
    assert result["spo2_percent"] is None
    assert result["respiratory_rate"] is None
    assert result["blood_glucose_mg_dl"] is None
    assert result["pain_score"] is None
    assert result["bmi"] is None


def test_zero_pain_is_valid_measurement(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {"pain_score": 0},
    )

    assert result["pain_score"] == 0


def test_zero_pulse_is_preserved(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 0},
    )

    assert result["pulse_rate"] == 0


@pytest.mark.parametrize(
    "height,weight,expected",
    [
        (175, 70, 22.86),
        (160, 64, 25.00),
        (180, 81, 25.00),
        (150, 45, 20.00),
    ],
)
def test_bmi_calculation(
    clinical_client,
    vital_url,
    height,
    weight,
    expected,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {
            "height_cm": height,
            "weight_kg": weight,
        },
    )

    assert result["bmi"] == pytest.approx(
        expected
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"height_cm": 175},
        {"weight_kg": 70},
    ],
)
def test_incomplete_bmi(
    clinical_client,
    vital_url,
    payload,
):

    result = record_vital(
        clinical_client,
        vital_url,
        payload,
    )

    assert result["bmi"] is None


def test_decimal_precision(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {
            "height_cm": 172.55,
            "weight_kg": 68.75,
            "temperature_c": 37.25,
        },
    )

    assert result["height_cm"] == 172.55
    assert result["weight_kg"] == 68.75
    assert result["temperature_c"] == 37.25


def test_notes_trimmed(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {
            "pulse_rate": 75,
            "notes": "  Fictional note  ",
        },
    )

    assert result["notes"] == "Fictional note"


def test_empty_notes_become_null(
    clinical_client,
    vital_url,
):

    result = record_vital(
        clinical_client,
        vital_url,
        {
            "pulse_rate": 75,
            "notes": "   ",
        },
    )

    assert result["notes"] is None


# ==========================================
# Input validation
# ==========================================


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"notes": "No measurements"},
        {"pulse_rate": None},
        {"height_cm": 0},
        {"height_cm": -1},
        {"height_cm": 301},
        {"weight_kg": 0},
        {"weight_kg": -1},
        {"weight_kg": 1001},
        {"temperature_c": 9},
        {"temperature_c": 61},
        {"temperature_c": 37.123},
        {"systolic_bp": 0},
        {"systolic_bp": 401},
        {"diastolic_bp": -1},
        {"diastolic_bp": 301},
        {
            "systolic_bp": 80,
            "diastolic_bp": 120,
        },
        {"pulse_rate": -1},
        {"pulse_rate": 401},
        {"pulse_rate": 75.5},
        {"pulse_rate": True},
        {"pulse_rate": "75"},
        {"spo2_percent": -1},
        {"spo2_percent": 101},
        {"respiratory_rate": -1},
        {"respiratory_rate": 201},
        {"blood_glucose_mg_dl": -1},
        {"blood_glucose_mg_dl": 3001},
        {"pain_score": -1},
        {"pain_score": 11},
        {"pain_score": 1.5},
        {
            "pulse_rate": 75,
            "notes": "x" * 2001,
        },
        {"height_cm": "NaN"},
        {"weight_kg": "Infinity"},
        {
            "pulse_rate": 75,
            "patient_id": 999,
        },
        {
            "pulse_rate": 75,
            "visit_id": 999,
        },
        {
            "pulse_rate": 75,
            "measured_by_doctor_id": 999,
        },
        {
            "pulse_rate": 75,
            "measured_at": "2000-01-01",
        },
        {
            "pulse_rate": 75,
            "bmi": 20,
        },
    ],
)
def test_invalid_measurement_payload(
    clinical_client,
    vital_url,
    payload,
):

    response = clinical_client.post(
        vital_url,
        json=payload,
    )

    assert response.status_code == 422


# ==========================================
# Measurement history
# ==========================================


def test_empty_measurement_history(
    clinical_client,
    vital_url,
):

    response = clinical_client.get(
        vital_url
    )

    assert response.status_code == 200
    assert response.json() == []


def test_multiple_measurements_preserved(
    clinical_client,
    vital_url,
):

    first = record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 90},
    )

    second = record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 75},
    )

    assert first["vital_id"] != (
        second["vital_id"]
    )

    response = clinical_client.get(
        vital_url
    )

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 2

    assert records[0]["pulse_rate"] == 75
    assert records[1]["pulse_rate"] == 90


def test_measurement_pagination(
    clinical_client,
    vital_url,
):

    record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 90},
    )

    record_vital(
        clinical_client,
        vital_url,
        {"pulse_rate": 80},
    )

    response = clinical_client.get(
        vital_url,
        params={
            "offset": 1,
            "limit": 1,
        },
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    assert response.json()[0][
        "pulse_rate"
    ] == 90


def test_measurement_details(
    clinical_client,
    vital_url,
):

    vital = record_vital(
        clinical_client,
        vital_url,
    )

    response = clinical_client.get(
        f"{vital_url}/{vital['vital_id']}"
    )

    assert response.status_code == 200

    assert response.json() == vital

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_unknown_measurement(
    clinical_client,
    vital_url,
):

    response = clinical_client.get(
        f"{vital_url}/999999999"
    )

    assert response.status_code == 404


def test_invalid_measurement_id(
    clinical_client,
    vital_url,
):

    response = clinical_client.get(
        f"{vital_url}/0"
    )

    assert response.status_code == 422


def test_measurement_isolation_between_visits(
    clinical_client,
    base_url,
    vital_url,
):

    vital = record_vital(
        clinical_client,
        vital_url,
    )

    other_visit = create_visit(
        clinical_client,
        base_url,
    )

    other_url = (
        f"{base_url}/"
        f"{other_visit['visit_code']}"
        "/vital-signs"
    )

    response = clinical_client.get(
        f"{other_url}/{vital['vital_id']}"
    )

    assert response.status_code == 404

    response = clinical_client.get(
        other_url
    )

    assert response.status_code == 200
    assert response.json() == []


# ==========================================
# Visit lifecycle
# ==========================================


def test_completed_visit_rejects_measurement(
    clinical_client,
    base_url,
    vital_url,
    db_session,
):

    visit_code = vital_url.split("/")[-2]

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == visit_code
        )
    )

    visit.status = "completed"

    visit.completed_at = max(
        utc_now(),
        visit.visit_date,
    )

    db_session.commit()

    response = clinical_client.post(
        vital_url,
        json={"pulse_rate": 75},
    )

    assert response.status_code == 409


def test_completed_visit_history_readable(
    clinical_client,
    vital_url,
    db_session,
):

    record_vital(
        clinical_client,
        vital_url,
    )

    visit_code = vital_url.split("/")[-2]

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == visit_code
        )
    )

    visit.status = "completed"

    visit.completed_at = max(
        utc_now(),
        visit.visit_date,
    )

    db_session.commit()

    response = clinical_client.get(
        vital_url
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_cancelled_visit_rejects_measurement(
    clinical_client,
    vital_url,
):

    visit_url = vital_url.rsplit(
        "/",
        1,
    )[0]

    response = clinical_client.post(
        f"{visit_url}/cancel",
        json={
            "cancellation_reason":
                "Accidental consultation",
        },
    )

    assert response.status_code == 200

    response = clinical_client.post(
        vital_url,
        json={"pulse_rate": 75},
    )

    assert response.status_code == 409


def test_measurement_prevents_visit_cancellation(
    clinical_client,
    vital_url,
):

    record_vital(
        clinical_client,
        vital_url,
    )

    visit_url = vital_url.rsplit(
        "/",
        1,
    )[0]

    response = clinical_client.post(
        f"{visit_url}/cancel",
        json={
            "cancellation_reason":
                "Attempted cancellation",
        },
    )

    assert response.status_code == 409


# ==========================================
# Authorization
# ==========================================


def test_missing_csrf(
    clinical_client,
    vital_url,
):

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    response = clinical_client.post(
        vital_url,
        json={"pulse_rate": 75},
    )

    assert response.status_code == 403


def test_missing_session(
    clinical_client,
    vital_url,
):

    clinical_client.cookies.clear()

    response = clinical_client.get(
        vital_url
    )

    assert response.status_code == 401


def test_revoked_grant(
    clinical_client,
    clinical_context,
    vital_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Test revocation"

    db_session.commit()

    response = clinical_client.post(
        vital_url,
        json={"pulse_rate": 75},
    )

    assert response.status_code == 403


def test_expired_grant(
    clinical_client,
    clinical_context,
    vital_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.created_at = (
        utc_now() - timedelta(minutes=10)
    )

    grant.expires_at = (
        utc_now() - timedelta(minutes=1)
    )

    db_session.commit()

    response = clinical_client.get(
        vital_url
    )

    assert response.status_code == 403


def test_unknown_visit(
    clinical_client,
    base_url,
):

    response = clinical_client.post(
        f"{base_url}/UNKNOWN/vital-signs",
        json={"pulse_rate": 75},
    )

    assert response.status_code == 404


def test_other_doctor_visit_rejected(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    from tests.test_identity_models import (
        create_doctor,
        create_affiliation,
    )

    doctor = create_doctor(
        db_session,
        number=902,
    )

    create_affiliation(
        db_session,
        doctor,
        clinical_context["hospital"],
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERVITALVISIT",
        patient_id=clinical_context["patient"].id,
        doctor_id=doctor.id,
        hospital_id=clinical_context["hospital"].id,
        visit_date=utc_now(),
        visit_type="outpatient",
        chief_complaint="Fictional consultation",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    response = clinical_client.post(
        f"{base_url}/{visit.visit_code}/vital-signs",
        json={"pulse_rate": 75},
    )

    assert response.status_code == 404


# ==========================================
# Audit verification
# ==========================================


def test_measurement_creation_audit(
    clinical_client,
    clinical_context,
    vital_url,
    db_session,
):

    vital = record_vital(
        clinical_client,
        vital_url,
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "vital_sign_created",

            AuditLog.resource_type
            == "vital_sign",

            AuditLog.resource_id
            == vital["vital_id"],
        )
    )

    assert audit is not None
    assert audit.outcome == "success"

    assert audit.actor_doctor_id == (
        clinical_context["doctor"].id
    )

    assert audit.target_patient_id == (
        clinical_context["patient"].id
    )

    assert audit.access_grant_id == (
        clinical_context["grant"].id
    )


def test_measurement_view_audit(
    clinical_client,
    vital_url,
    db_session,
):

    vital = record_vital(
        clinical_client,
        vital_url,
    )

    response = clinical_client.get(
        f"{vital_url}/{vital['vital_id']}"
    )

    assert response.status_code == 200

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "vital_sign_viewed",

            AuditLog.resource_id
            == vital["vital_id"],
        )
    )

    assert audit is not None


def test_invalid_payload_creates_no_measurement(
    clinical_client,
    vital_url,
    db_session,
):

    response = clinical_client.post(
        vital_url,
        json={"pulse_rate": -1},
    )

    assert response.status_code == 422

    count = db_session.scalar(
        select(func.count(VitalSign.id))
    )

    assert count == 0


def test_audit_failure_rolls_back_measurement(
    clinical_client,
    vital_url,
    db_session,
    monkeypatch,
):

    def failing_audit(*args, **kwargs):
        raise RuntimeError(
            "Simulated audit failure"
        )

    monkeypatch.setattr(
        "app.services.clinical_transaction_service."
        "audit_clinical_operation",
        failing_audit,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated audit failure",
    ):

        clinical_client.post(
            vital_url,
            json={"pulse_rate": 75},
        )

    count = db_session.scalar(
        select(func.count(VitalSign.id))
    )

    assert count == 0


# ==========================================
# No destructive operations
# ==========================================


@pytest.mark.parametrize(
    "method",
    ["PATCH", "PUT", "DELETE"],
)
def test_measurements_cannot_be_overwritten(
    clinical_client,
    vital_url,
    method,
):

    vital = record_vital(
        clinical_client,
        vital_url,
    )

    response = clinical_client.request(
        method,
        f"{vital_url}/{vital['vital_id']}",
    )

    assert response.status_code == 405
