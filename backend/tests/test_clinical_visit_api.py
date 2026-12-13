
from datetime import timedelta

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.database.mixins import utc_now
from app.database.session import get_db
from app.main import app

from app.models import (
    AuditLog,
    HospitalVisit,
    VitalSign,
)

from app.services.session_service import (
    create_session,
)

from app.services.patient_access_service import (
    create_access_grant,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


@pytest.fixture
def clinical_context(db_session):

    patient = create_patient(
        db_session,
        number=901,
    )

    doctor = create_doctor(
        db_session,
        number=901,
    )

    hospital = create_hospital(
        db_session,
        number=901,
    )

    create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=doctor.id,
    )

    grant = create_access_grant(
        db_session,
        session=credentials.session,
        patient=patient,
        hospital_id=hospital.id,
        access_reason=(
            "Fictional consultation testing"
        ),
        verification_method="dob",
        verified_dob=patient.date_of_birth,
    )

    db_session.commit()

    return {
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
        "credentials": credentials,
        "grant": grant,
    }


@pytest.fixture
def clinical_client(
    db_session,
    clinical_context,
):

    def override_get_db():
        yield db_session

    app.dependency_overrides[
        get_db
    ] = override_get_db

    credentials = clinical_context[
        "credentials"
    ]

    try:

        with TestClient(app) as client:

            client.cookies.set(
                settings.SESSION_COOKIE_NAME,
                credentials.session_token,
            )

            client.cookies.set(
                settings.CSRF_COOKIE_NAME,
                credentials.csrf_token,
            )

            client.headers.update({
                settings.CSRF_HEADER_NAME:
                    credentials.csrf_token,
            })

            yield client

    finally:

        app.dependency_overrides.pop(
            get_db,
            None,
        )


@pytest.fixture
def base_url(clinical_context):

    grant_id = clinical_context[
        "grant"
    ].id

    return (
        f"/api/doctor/clinical/"
        f"{grant_id}/visits"
    )


def create_visit(client, base_url):

    response = client.post(
        base_url,
        json={
            "visit_type": "outpatient",
            "chief_complaint":
                "Fictional headache complaint",
        },
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


# ==========================================
# Creation and ownership
# ==========================================


def test_create_visit(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    assert result["status"] == "in_progress"

    assert result["patient_code"] == (
        clinical_context["patient"].patient_code
    )

    assert result["doctor_code"] == (
        clinical_context["doctor"].doctor_code
    )

    assert result["hospital_id"] == (
        clinical_context["hospital"].id
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == result["visit_code"]
        )
    )

    assert visit is not None

    assert visit.patient_id == (
        clinical_context["patient"].id
    )

    assert visit.doctor_id == (
        clinical_context["doctor"].id
    )

    assert visit.completed_at is None


@pytest.mark.parametrize(
    "visit_type",
    [
        "outpatient",
        "inpatient",
        "emergency",
        "follow_up",
    ],
)
def test_supported_visit_types(
    clinical_client,
    base_url,
    visit_type,
):

    response = clinical_client.post(
        base_url,
        json={
            "visit_type": visit_type,
            "chief_complaint":
                "Fictional consultation",
        },
    )

    assert response.status_code == 201
    assert response.json()[
        "visit_type"
    ] == visit_type


@pytest.mark.parametrize(
    "payload",
    [
        {
            "chief_complaint": "",
        },
        {
            "chief_complaint": "   ",
        },
        {
            "chief_complaint": "ab",
        },
        {
            "chief_complaint": "x" * 2001,
        },
        {
            "chief_complaint": "Test complaint",
            "visit_type": "invalid",
        },
        {
            "chief_complaint": "Test complaint",
            "patient_id": 999,
        },
        {
            "chief_complaint": "Test complaint",
            "doctor_id": 999,
        },
        {
            "chief_complaint": "Test complaint",
            "hospital_id": 999,
        },
        {
            "chief_complaint": "Test complaint",
            "status": "completed",
        },
        {
            "chief_complaint": "Test complaint",
            "visit_date": "2000-01-01",
        },
    ],
)
def test_invalid_creation_payload(
    clinical_client,
    base_url,
    payload,
):

    response = clinical_client.post(
        base_url,
        json=payload,
    )

    assert response.status_code == 422


def test_each_visit_has_unique_code(
    clinical_client,
    base_url,
):

    first = create_visit(
        clinical_client,
        base_url,
    )

    second = create_visit(
        clinical_client,
        base_url,
    )

    assert first["visit_code"] != (
        second["visit_code"]
    )


# ==========================================
# Retrieval
# ==========================================


def test_list_visits(
    clinical_client,
    base_url,
):

    create_visit(clinical_client, base_url)
    create_visit(clinical_client, base_url)

    response = clinical_client.get(base_url)

    assert response.status_code == 200
    assert len(response.json()) == 2

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_visit_pagination(
    clinical_client,
    base_url,
):

    create_visit(clinical_client, base_url)
    create_visit(clinical_client, base_url)

    response = clinical_client.get(
        base_url,
        params={"limit": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_visit_details(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    response = clinical_client.get(
        f"{base_url}/{visit['visit_code']}"
    )

    assert response.status_code == 200

    assert response.json()[
        "visit_code"
    ] == visit["visit_code"]


def test_unknown_visit(
    clinical_client,
    base_url,
):

    response = clinical_client.get(
        f"{base_url}/UNKNOWN"
    )

    assert response.status_code == 404


# ==========================================
# Update
# ==========================================


def test_update_visit(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    response = clinical_client.patch(
        f"{base_url}/{visit['visit_code']}",
        json={
            "visit_type": "follow_up",
            "chief_complaint":
                "Fictional treatment review",
        },
    )

    assert response.status_code == 200

    assert response.json()[
        "visit_type"
    ] == "follow_up"

    assert response.json()[
        "chief_complaint"
    ] == "Fictional treatment review"


def test_completed_visit_not_editable(
    clinical_client,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == result["visit_code"]
        )
    )

    visit.status = "completed"

    visit.completed_at = max(
        utc_now(),
        visit.visit_date,
    )

    db_session.commit()

    response = clinical_client.patch(
        f"{base_url}/{visit.visit_code}",
        json={
            "visit_type": "outpatient",
            "chief_complaint":
                "Attempted modification",
        },
    )

    assert response.status_code == 409


# ==========================================
# Cancellation
# ==========================================


def test_cancel_visit(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    response = clinical_client.post(
        f"{base_url}/{visit['visit_code']}/cancel",
        json={
            "cancellation_reason":
                "Accidental consultation creation",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["completed_at"] is None


def test_cancelled_visit_not_editable(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    url = (
        f"{base_url}/{visit['visit_code']}"
    )

    response = clinical_client.post(
        f"{url}/cancel",
        json={
            "cancellation_reason":
                "Accidental consultation",
        },
    )

    assert response.status_code == 200

    response = clinical_client.patch(
        url,
        json={
            "visit_type": "outpatient",
            "chief_complaint":
                "Attempted modification",
        },
    )

    assert response.status_code == 409


def test_visit_with_vitals_not_cancellable(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == result["visit_code"]
        )
    )

    vital = VitalSign(
        visit_id=visit.id,
        measured_by_doctor_id=(
            clinical_context["doctor"].id
        ),
        measured_at=utc_now(),
        pulse_rate=75,
    )

    db_session.add(vital)
    db_session.commit()

    response = clinical_client.post(
        f"{base_url}/{visit.visit_code}/cancel",
        json={
            "cancellation_reason":
                "Attempted cancellation",
        },
    )

    assert response.status_code == 409


# ==========================================
# Authorization
# ==========================================


def test_missing_csrf_rejected(
    clinical_client,
    base_url,
):

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    response = clinical_client.post(
        base_url,
        json={
            "chief_complaint":
                "Fictional consultation",
        },
    )

    assert response.status_code == 403


def test_missing_session_rejected(
    clinical_client,
    base_url,
):

    clinical_client.cookies.clear()

    response = clinical_client.get(base_url)

    assert response.status_code == 401


def test_expired_grant_rejected(
    clinical_client,
    clinical_context,
    base_url,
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

    response = clinical_client.post(
        base_url,
        json={
            "chief_complaint":
                "Fictional consultation",
        },
    )

    assert response.status_code == 403


def test_revoked_grant_rejected(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Test revocation"

    db_session.commit()

    response = clinical_client.get(base_url)

    assert response.status_code == 403


def test_other_patient_visit_hidden(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    patient = create_patient(
        db_session,
        number=902,
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERPATIENT",
        patient_id=patient.id,
        doctor_id=clinical_context["doctor"].id,
        hospital_id=clinical_context["hospital"].id,
        visit_date=utc_now(),
        visit_type="outpatient",
        chief_complaint="Other fictional patient",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    response = clinical_client.get(
        f"{base_url}/{visit.visit_code}"
    )

    assert response.status_code == 404

    response = clinical_client.get(base_url)

    assert response.status_code == 200
    assert response.json() == []


def test_other_doctor_visit_hidden(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    other_doctor = create_doctor(
        db_session,
        number=902,
    )

    create_affiliation(
        db_session,
        other_doctor,
        clinical_context["hospital"],
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERDOCTOR",
        patient_id=clinical_context["patient"].id,
        doctor_id=other_doctor.id,
        hospital_id=clinical_context["hospital"].id,
        visit_date=utc_now(),
        visit_type="outpatient",
        chief_complaint="Other doctor consultation",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    response = clinical_client.patch(
        f"{base_url}/{visit.visit_code}",
        json={
            "visit_type": "outpatient",
            "chief_complaint":
                "Unauthorized modification",
        },
    )

    assert response.status_code == 404


def test_other_hospital_visit_hidden(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    other_hospital = create_hospital(
        db_session,
        number=902,
    )

    create_affiliation(
        db_session,
        clinical_context["doctor"],
        other_hospital,
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERHOSPITAL",
        patient_id=clinical_context["patient"].id,
        doctor_id=clinical_context["doctor"].id,
        hospital_id=other_hospital.id,
        visit_date=utc_now(),
        visit_type="outpatient",
        chief_complaint="Other hospital consultation",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    response = clinical_client.get(
        f"{base_url}/{visit.visit_code}"
    )

    assert response.status_code == 404


# ==========================================
# Audit verification
# ==========================================


def test_creation_audit(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == result["visit_code"]
        )
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "hospital_visit_created",

            AuditLog.resource_type
            == "hospital_visit",

            AuditLog.resource_id
            == visit.id,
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


def test_update_audit(
    clinical_client,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    response = clinical_client.patch(
        f"{base_url}/{result['visit_code']}",
        json={
            "visit_type": "outpatient",
            "chief_complaint":
                "Updated fictional complaint",
        },
    )

    assert response.status_code == 200

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "hospital_visit_updated"
        )
    )

    assert audit is not None


def test_cancellation_audit(
    clinical_client,
    base_url,
    db_session,
):

    result = create_visit(
        clinical_client,
        base_url,
    )

    response = clinical_client.post(
        f"{base_url}/{result['visit_code']}/cancel",
        json={
            "cancellation_reason":
                "Accidental consultation",
        },
    )

    assert response.status_code == 200

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "hospital_visit_cancelled"
        )
    )

    assert audit is not None
