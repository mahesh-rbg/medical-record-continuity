
from datetime import timedelta

import pytest

from sqlalchemy import select, func

from app.core.config import settings
from app.database.mixins import utc_now

from app.models import (
    AuditLog,
    HospitalVisit,
    MedicalRecord,
    RecordVersion,
)

from app.services.record_version_service import (
    calculate_snapshot_checksum,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


@pytest.fixture
def record_url(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    return (
        f"{base_url}/"
        f"{visit['visit_code']}/medical-record"
    )


def create_record(
    client,
    url,
    payload=None,
):

    if payload is None:
        payload = {
            "symptoms": "Fictional symptoms",
        }

    response = client.post(
        url,
        json=payload,
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


def update_record(
    client,
    url,
    version=1,
    **fields,
):

    response = client.patch(
        url,
        json={
            "expected_version": version,
            "change_reason": "Clinical update",
            **fields,
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()


def get_db_record(
    db_session,
    record_code,
):

    return db_session.scalar(
        select(MedicalRecord).where(
            MedicalRecord.record_code
            == record_code
        )
    )


def get_versions(
    db_session,
    record_id,
):

    return list(
        db_session.scalars(
            select(RecordVersion)
            .where(
                RecordVersion.medical_record_id
                == record_id
            )
            .order_by(
                RecordVersion.version_number
            )
        ).all()
    )


# ==========================================
# Record creation
# ==========================================


def test_create_full_medical_record(
    clinical_client,
    clinical_context,
    record_url,
):

    payload = {
        "symptoms": "Fictional symptoms",
        "symptom_duration": "Three days",
        "medical_history": "Demo history",
        "allergy_summary": "Not assessed",
        "current_medications": "Demo medication",
        "physical_examination": "Demo examination",
        "provisional_diagnosis": "Demo provisional",
        "final_diagnosis": "Demo diagnosis",
        "diagnosis_code": "DEMO01",
        "treatment_plan": "Demo treatment",
        "clinical_notes": "Demo notes",
        "patient_instructions": "Demo instructions",
    }

    result = create_record(
        clinical_client,
        record_url,
        payload,
    )

    for field, value in payload.items():

        assert result[field] == value

    assert result["status"] == "draft"
    assert result["version_number"] == 1
    assert result["finalized_at"] is None
    assert result["is_archived"] is False
    assert result["archived_at"] is None

    assert result["doctor_code"] == (
        clinical_context["doctor"].doctor_code
    )

    assert result["hospital_code"] == (
        clinical_context["hospital"].hospital_code
    )


def test_create_empty_draft(
    clinical_client,
    record_url,
):

    result = create_record(
        clinical_client,
        record_url,
        {},
    )

    assert result["status"] == "draft"
    assert result["symptoms"] is None
    assert result["final_diagnosis"] is None
    assert result["treatment_plan"] is None


def test_whitespace_normalization(
    clinical_client,
    record_url,
):

    result = create_record(
        clinical_client,
        record_url,
        {
            "symptoms": "  Demo symptoms  ",
            "clinical_notes": "   ",
        },
    )

    assert result["symptoms"] == "Demo symptoms"
    assert result["clinical_notes"] is None


def test_duplicate_record_rejected(
    clinical_client,
    record_url,
    db_session,
):

    create_record(
        clinical_client,
        record_url,
    )

    response = clinical_client.post(
        record_url,
        json={
            "symptoms": "Duplicate draft",
        },
    )

    assert response.status_code == 409

    assert db_session.scalar(
        select(func.count(MedicalRecord.id))
    ) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"symptoms": 123},
        {"symptoms": "x" * 10001},
        {"symptom_duration": "x" * 151},
        {"diagnosis_code": "x" * 31},
        {"patient_id": 999},
        {"visit_id": 999},
        {"doctor_id": 999},
        {"hospital_id": 999},
        {"status": "finalized"},
        {"version_number": 5},
        {"is_archived": True},
        {"record_code": "INJECTED"},
        {"finalized_at": "2026-01-01"},
        {"finalized_by_doctor_id": 999},
    ],
)
def test_invalid_creation_payload(
    clinical_client,
    record_url,
    payload,
):

    response = clinical_client.post(
        record_url,
        json=payload,
    )

    assert response.status_code == 422


# ==========================================
# Retrieval
# ==========================================


def test_retrieve_record(
    clinical_client,
    record_url,
):

    created = create_record(
        clinical_client,
        record_url,
    )

    response = clinical_client.get(
        record_url
    )

    assert response.status_code == 200
    assert response.json() == created

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_missing_record(
    clinical_client,
    record_url,
):

    response = clinical_client.get(
        record_url
    )

    assert response.status_code == 404


def test_records_isolated_by_visit(
    clinical_client,
    base_url,
    record_url,
):

    first = create_record(
        clinical_client,
        record_url,
    )

    visit = create_visit(
        clinical_client,
        base_url,
    )

    other_url = (
        f"{base_url}/"
        f"{visit['visit_code']}/medical-record"
    )

    assert clinical_client.get(
        other_url
    ).status_code == 404

    second = create_record(
        clinical_client,
        other_url,
    )

    assert first["record_code"] != (
        second["record_code"]
    )


# ==========================================
# Draft editing
# ==========================================


def test_update_draft(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    result = update_record(
        clinical_client,
        record_url,
        final_diagnosis="Updated diagnosis",
        treatment_plan="Updated treatment",
    )

    assert result["version_number"] == 2

    assert result["final_diagnosis"] == (
        "Updated diagnosis"
    )

    assert result["treatment_plan"] == (
        "Updated treatment"
    )

    assert result["symptoms"] == (
        "Fictional symptoms"
    )

    assert result["status"] == "draft"


def test_multiple_draft_updates(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    update_record(
        clinical_client,
        record_url,
        version=1,
        clinical_notes="Second version",
    )

    result = update_record(
        clinical_client,
        record_url,
        version=2,
        clinical_notes="Third version",
    )

    assert result["version_number"] == 3


def test_explicit_null_clears_field(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
        {
            "symptoms": "Demo symptoms",
            "clinical_notes": "Temporary note",
        },
    )

    result = update_record(
        clinical_client,
        record_url,
        clinical_notes=None,
    )

    assert result["clinical_notes"] is None

    assert result["symptoms"] == (
        "Demo symptoms"
    )


def test_stale_version_rejected(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    update_record(
        clinical_client,
        record_url,
        clinical_notes="First update",
    )

    response = clinical_client.patch(
        record_url,
        json={
            "expected_version": 1,
            "change_reason": "Stale update",
            "clinical_notes": "Overwrite attempt",
        },
    )

    assert response.status_code == 409

    result = clinical_client.get(
        record_url
    ).json()

    assert result["version_number"] == 2

    assert result["clinical_notes"] == (
        "First update"
    )


def test_no_change_rejected(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    response = clinical_client.patch(
        record_url,
        json={
            "expected_version": 1,
            "change_reason": "No actual change",
            "symptoms": "Fictional symptoms",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {
            "clinical_notes": "Missing version",
            "change_reason": "Demo update",
        },
        {
            "expected_version": 1,
            "clinical_notes": "Missing reason",
        },
        {
            "expected_version": 1,
            "change_reason": "No clinical fields",
        },
        {
            "expected_version": 0,
            "change_reason": "Invalid version",
            "clinical_notes": "Demo",
        },
        {
            "expected_version": True,
            "change_reason": "Invalid version",
            "clinical_notes": "Demo",
        },
        {
            "expected_version": "1",
            "change_reason": "Invalid version",
            "clinical_notes": "Demo",
        },
        {
            "expected_version": 1,
            "change_reason": " ",
            "clinical_notes": "Demo",
        },
        {
            "expected_version": 1,
            "change_reason": "x" * 501,
            "clinical_notes": "Demo",
        },
        {
            "expected_version": 1,
            "change_reason": "Invalid status",
            "clinical_notes": "Demo",
            "status": "finalized",
        },
        {
            "expected_version": 1,
            "change_reason": "Invalid ownership",
            "clinical_notes": "Demo",
            "doctor_id": 999,
        },
    ],
)
def test_invalid_update_payload(
    clinical_client,
    record_url,
    payload,
):

    create_record(
        clinical_client,
        record_url,
    )

    response = clinical_client.patch(
        record_url,
        json=payload,
    )

    assert response.status_code == 422


# ==========================================
# Version history
# ==========================================


def test_initial_version_snapshot(
    clinical_client,
    clinical_context,
    record_url,
    db_session,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    versions = get_versions(
        db_session,
        record.id,
    )

    assert len(versions) == 1

    version = versions[0]

    assert version.version_number == 1
    assert version.change_type == "created"

    assert version.changed_by_doctor_id == (
        clinical_context["doctor"].id
    )

    assert version.snapshot_data["symptoms"] == (
        "Fictional symptoms"
    )

    assert version.snapshot_checksum == (
        calculate_snapshot_checksum(
            version.snapshot_data
        )
    )


def test_previous_versions_preserved(
    clinical_client,
    record_url,
    db_session,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    update_record(
        clinical_client,
        record_url,
        symptoms="Updated symptoms",
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    versions = get_versions(
        db_session,
        record.id,
    )

    assert len(versions) == 2

    assert versions[0].version_number == 1
    assert versions[1].version_number == 2

    assert versions[0].snapshot_data[
        "symptoms"
    ] == "Fictional symptoms"

    assert versions[1].snapshot_data[
        "symptoms"
    ] == "Updated symptoms"

    assert versions[1].change_type == "updated"

    assert versions[1].change_reason == (
        "Clinical update"
    )

    assert versions[0].snapshot_checksum != (
        versions[1].snapshot_checksum
    )


def test_checksum_detects_changed_snapshot():

    snapshot = {
        "version_number": 1,
        "symptoms": "Original",
    }

    original = calculate_snapshot_checksum(
        snapshot
    )

    snapshot["symptoms"] = "Changed"

    assert calculate_snapshot_checksum(
        snapshot
    ) != original


def test_checksum_independent_of_key_order():

    first = {
        "symptoms": "Demo",
        "version_number": 1,
    }

    second = {
        "version_number": 1,
        "symptoms": "Demo",
    }

    assert calculate_snapshot_checksum(
        first
    ) == calculate_snapshot_checksum(
        second
    )


# ==========================================
# Record lifecycle protection
# ==========================================


@pytest.mark.parametrize(
    "status",
    ["finalized", "amended"],
)
def test_finalized_record_cannot_be_edited(
    clinical_client,
    clinical_context,
    record_url,
    db_session,
    status,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    record.status = status
    record.finalized_at = utc_now()

    record.finalized_by_doctor_id = (
        clinical_context["doctor"].id
    )

    db_session.commit()

    response = clinical_client.patch(
        record_url,
        json={
            "expected_version": 1,
            "change_reason": "Edit attempt",
            "clinical_notes": "Unauthorized change",
        },
    )

    assert response.status_code == 409


def test_archived_record_cannot_be_edited(
    clinical_client,
    record_url,
    db_session,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    record.is_archived = True
    record.archived_at = utc_now()

    db_session.commit()

    response = clinical_client.patch(
        record_url,
        json={
            "expected_version": 1,
            "change_reason": "Edit attempt",
            "clinical_notes": "Archived edit",
        },
    )

    assert response.status_code == 409


def test_completed_visit_rejects_record_creation(
    clinical_client,
    record_url,
    db_session,
):

    visit_code = record_url.split("/")[-2]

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
        record_url,
        json={},
    )

    assert response.status_code == 409


def test_cancelled_visit_rejects_record_creation(
    clinical_client,
    record_url,
):

    visit_url = record_url.rsplit(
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
        record_url,
        json={},
    )

    assert response.status_code == 409


def test_record_prevents_visit_cancellation(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    visit_url = record_url.rsplit(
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


def test_creation_requires_csrf(
    clinical_client,
    record_url,
):

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    response = clinical_client.post(
        record_url,
        json={},
    )

    assert response.status_code == 403


def test_update_requires_csrf(
    clinical_client,
    record_url,
):

    create_record(
        clinical_client,
        record_url,
    )

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    response = clinical_client.patch(
        record_url,
        json={
            "expected_version": 1,
            "change_reason": "Demo update",
            "clinical_notes": "Demo",
        },
    )

    assert response.status_code == 403


def test_missing_session(
    clinical_client,
    record_url,
):

    clinical_client.cookies.clear()

    response = clinical_client.get(
        record_url
    )

    assert response.status_code == 401


def test_revoked_grant(
    clinical_client,
    clinical_context,
    record_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Test revocation"

    db_session.commit()

    response = clinical_client.post(
        record_url,
        json={},
    )

    assert response.status_code == 403


def test_expired_grant(
    clinical_client,
    clinical_context,
    record_url,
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
        record_url
    )

    assert response.status_code == 403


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
        number=903,
    )

    create_affiliation(
        db_session,
        doctor,
        clinical_context["hospital"],
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERRECORDVISIT",

        patient_id=(
            clinical_context["patient"].id
        ),

        doctor_id=doctor.id,

        hospital_id=(
            clinical_context["hospital"].id
        ),

        visit_date=utc_now(),
        visit_type="outpatient",

        chief_complaint="Demo consultation",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    url = (
        f"{base_url}/"
        f"{visit.visit_code}/medical-record"
    )

    assert clinical_client.post(
        url,
        json={},
    ).status_code == 404

    assert clinical_client.get(
        url
    ).status_code == 404


# ==========================================
# Audit and transaction integrity
# ==========================================


def test_creation_audit(
    clinical_client,
    clinical_context,
    record_url,
    db_session,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "medical_record_created",

            AuditLog.resource_id
            == record.id,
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
    record_url,
    db_session,
):

    result = create_record(
        clinical_client,
        record_url,
    )

    update_record(
        clinical_client,
        record_url,
        clinical_notes="Updated notes",
    )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action
            == "medical_record_updated",

            AuditLog.resource_id
            == record.id,
        )
    )

    assert audit is not None


def test_creation_audit_failure_rolls_back(
    clinical_client,
    record_url,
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
            record_url,
            json={},
        )

    assert db_session.scalar(
        select(func.count(MedicalRecord.id))
    ) == 0

    assert db_session.scalar(
        select(func.count(RecordVersion.id))
    ) == 0


def test_update_audit_failure_rolls_back(
    clinical_client,
    record_url,
    db_session,
    monkeypatch,
):

    result = create_record(
        clinical_client,
        record_url,
    )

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

        clinical_client.patch(
            record_url,
            json={
                "expected_version": 1,
                "change_reason": "Demo update",
                "symptoms": "Failed update",
            },
        )

    record = get_db_record(
        db_session,
        result["record_code"],
    )

    assert record.version_number == 1

    assert record.symptoms == (
        "Fictional symptoms"
    )

    assert len(
        get_versions(
            db_session,
            record.id,
        )
    ) == 1


def test_version_failure_rolls_back_creation(
    clinical_client,
    record_url,
    db_session,
    monkeypatch,
):

    def failing_version(*args, **kwargs):
        raise RuntimeError(
            "Simulated version failure"
        )

    monkeypatch.setattr(
        "app.services.clinical_record_service."
        "create_record_version",
        failing_version,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated version failure",
    ):

        clinical_client.post(
            record_url,
            json={},
        )

    assert db_session.scalar(
        select(func.count(MedicalRecord.id))
    ) == 0


@pytest.mark.parametrize(
    "method",
    ["DELETE", "PUT"],
)
def test_destructive_methods_unavailable(
    clinical_client,
    record_url,
    method,
):

    create_record(
        clinical_client,
        record_url,
    )

    response = clinical_client.request(
        method,
        record_url,
    )

    assert response.status_code == 405
