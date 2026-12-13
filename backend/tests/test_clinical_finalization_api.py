import pytest

from sqlalchemy import select

from app.models import (
    MedicalRecord,
    RecordVersion,
    AuditLog,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


@pytest.fixture
def consultation(clinical_client, base_url):

    visit = create_visit(clinical_client, base_url)

    visit_url = f"{base_url}/{visit['visit_code']}"

    return visit_url


@pytest.fixture
def draft_record(clinical_client, consultation):

    url = f"{consultation}/medical-record"

    response = clinical_client.post(
        url,
        json={
            "symptoms": "Fictional headache",
            "final_diagnosis": "Fictional diagnosis",
            "treatment_plan": "Fictional treatment plan",
        },
    )

    assert response.status_code == 201, response.text

    return url


def finalize(client, url, version=1):

    return client.post(
        f"{url}/finalize",
        json={
            "expected_version": version,
            "change_reason": "Clinical documentation reviewed",
        },
    )


@pytest.fixture
def finalized_record(clinical_client, draft_record):

    response = finalize(
        clinical_client,
        draft_record,
    )

    assert response.status_code == 200, response.text

    return draft_record


def test_finalize_record(clinical_client, draft_record):

    response = finalize(clinical_client, draft_record)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "finalized"
    assert data["version_number"] == 2
    assert data["finalized_at"] is not None


def test_finalize_twice(
    clinical_client,
    finalized_record,
):

    response = finalize(
        clinical_client,
        finalized_record,
        version=2,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"final_diagnosis": "Fictional diagnosis"},
        {"treatment_plan": "Fictional treatment"},
        {
            "final_diagnosis": " ",
            "treatment_plan": "Fictional treatment",
        },
        {
            "final_diagnosis": "Fictional diagnosis",
            "treatment_plan": " ",
        },
    ],
)
def test_finalize_requires_clinical_fields(
    clinical_client,
    consultation,
    payload,
):

    url = f"{consultation}/medical-record"

    response = clinical_client.post(url, json=payload)

    assert response.status_code == 201

    response = finalize(clinical_client, url)

    assert response.status_code == 409

    record = clinical_client.get(url).json()

    assert record["status"] == "draft"
    assert record["version_number"] == 1


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"expected_version": 1},
        {"change_reason": "Reviewed"},
        {
            "expected_version": 0,
            "change_reason": "Reviewed",
        },
        {
            "expected_version": True,
            "change_reason": "Reviewed",
        },
        {
            "expected_version": "1",
            "change_reason": "Reviewed",
        },
        {
            "expected_version": 1,
            "change_reason": " ",
        },
        {
            "expected_version": 1,
            "change_reason": "Reviewed",
            "doctor_id": 123,
        },
    ],
)
def test_invalid_finalize_payload(
    clinical_client,
    draft_record,
    payload,
):

    response = clinical_client.post(
        f"{draft_record}/finalize",
        json=payload,
    )

    assert response.status_code == 422


def test_stale_finalization(
    clinical_client,
    draft_record,
):

    response = finalize(
        clinical_client,
        draft_record,
        version=2,
    )

    assert response.status_code == 409


def test_cannot_edit_finalized_record(
    clinical_client,
    finalized_record,
):

    response = clinical_client.patch(
        finalized_record,
        json={
            "expected_version": 2,
            "change_reason": "Attempted edit",
            "clinical_notes": "New fictional notes",
        },
    )

    assert response.status_code == 409


def test_amend_record(
    clinical_client,
    finalized_record,
):

    original = clinical_client.get(
        finalized_record
    ).json()

    response = clinical_client.post(
        f"{finalized_record}/amend",
        json={
            "expected_version": 2,
            "change_reason": "Corrected fictional diagnosis",
            "final_diagnosis": "Updated fictional diagnosis",
        },
    )

    assert response.status_code == 200

    amended = response.json()

    assert amended["status"] == "amended"
    assert amended["version_number"] == 3

    assert (
        amended["finalized_at"]
        == original["finalized_at"]
    )

    assert (
        amended["final_diagnosis"]
        == "Updated fictional diagnosis"
    )


def test_cannot_amend_draft(
    clinical_client,
    draft_record,
):

    response = clinical_client.post(
        f"{draft_record}/amend",
        json={
            "expected_version": 1,
            "change_reason": "Attempted amendment",
            "clinical_notes": "Fictional notes",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "updates",
    [
        {"final_diagnosis": None},
        {"treatment_plan": None},
        {"final_diagnosis": " "},
        {"treatment_plan": " "},
        {"final_diagnosis": "Fictional diagnosis"},
    ],
)
def test_invalid_amendment_preserves_record(
    clinical_client,
    finalized_record,
    updates,
):

    response = clinical_client.post(
        f"{finalized_record}/amend",
        json={
            "expected_version": 2,
            "change_reason": "Fictional correction",
            **updates,
        },
    )

    assert response.status_code == 409

    record = clinical_client.get(
        finalized_record
    ).json()

    assert record["version_number"] == 2
    assert record["status"] == "finalized"
    assert record["final_diagnosis"] == "Fictional diagnosis"


def test_stale_amendment(
    clinical_client,
    finalized_record,
):

    response = clinical_client.post(
        f"{finalized_record}/amend",
        json={
            "expected_version": 1,
            "change_reason": "Fictional correction",
            "clinical_notes": "Updated notes",
        },
    )

    assert response.status_code == 409


def test_version_history(
    clinical_client,
    finalized_record,
):

    response = clinical_client.get(
        f"{finalized_record}/versions"
    )

    assert response.status_code == 200

    versions = response.json()

    assert len(versions) == 2

    assert [
        version["version_number"]
        for version in versions
    ] == [2, 1]

    assert versions[0]["change_type"] == "finalized"
    assert versions[1]["change_type"] == "created"

    assert all(
        version["checksum_valid"]
        for version in versions
    )


def test_version_detail(
    clinical_client,
    finalized_record,
):

    response = clinical_client.get(
        f"{finalized_record}/versions/1"
    )

    assert response.status_code == 200

    version = response.json()

    assert version["version_number"] == 1
    assert version["snapshot_data"]["status"] == "draft"

    assert "visit_id" not in version["snapshot_data"]
    assert (
        "finalized_by_doctor_id"
        not in version["snapshot_data"]
    )


def test_unknown_version(
    clinical_client,
    finalized_record,
):

    response = clinical_client.get(
        f"{finalized_record}/versions/999"
    )

    assert response.status_code == 404


def test_version_pagination(
    clinical_client,
    finalized_record,
):

    response = clinical_client.get(
        f"{finalized_record}/versions",
        params={"offset": 1, "limit": 1},
    )

    assert response.status_code == 200

    versions = response.json()

    assert len(versions) == 1
    assert versions[0]["version_number"] == 1


def test_amendment_preserves_old_snapshot(
    clinical_client,
    finalized_record,
):

    original = clinical_client.get(
        f"{finalized_record}/versions/2"
    ).json()

    response = clinical_client.post(
        f"{finalized_record}/amend",
        json={
            "expected_version": 2,
            "change_reason": "Corrected fictional diagnosis",
            "final_diagnosis": "Corrected diagnosis",
        },
    )

    assert response.status_code == 200

    historical = clinical_client.get(
        f"{finalized_record}/versions/2"
    ).json()

    assert historical == original


def test_complete_consultation(
    clinical_client,
    finalized_record,
):

    visit_url = finalized_record.removesuffix(
        "/medical-record"
    )

    response = clinical_client.post(
        f"{visit_url}/complete"
    )

    assert response.status_code == 200

    visit = response.json()

    assert visit["status"] == "completed"
    assert visit["completed_at"] is not None


def test_complete_without_record(
    clinical_client,
    consultation,
):

    response = clinical_client.post(
        f"{consultation}/complete"
    )

    assert response.status_code == 404


def test_complete_with_draft(
    clinical_client,
    draft_record,
):

    visit_url = draft_record.removesuffix(
        "/medical-record"
    )

    response = clinical_client.post(
        f"{visit_url}/complete"
    )

    assert response.status_code == 409


def test_complete_twice(
    clinical_client,
    finalized_record,
):

    visit_url = finalized_record.removesuffix(
        "/medical-record"
    )

    first = clinical_client.post(
        f"{visit_url}/complete"
    )

    second = clinical_client.post(
        f"{visit_url}/complete"
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_amend_completed_consultation(
    clinical_client,
    finalized_record,
):

    visit_url = finalized_record.removesuffix(
        "/medical-record"
    )

    response = clinical_client.post(
        f"{visit_url}/complete"
    )

    assert response.status_code == 200

    completed_at = response.json()["completed_at"]

    response = clinical_client.post(
        f"{finalized_record}/amend",
        json={
            "expected_version": 2,
            "change_reason": "Post-consultation correction",
            "clinical_notes": "Corrected fictional notes",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "amended"

    visit = clinical_client.get(visit_url).json()

    assert visit["status"] == "completed"
    assert visit["completed_at"] == completed_at


def test_corrupted_snapshot_blocks_finalization(
    clinical_client,
    draft_record,
    db_session,
):

    record_code = clinical_client.get(
        draft_record
    ).json()["record_code"]

    record = db_session.scalar(
        select(MedicalRecord).where(
            MedicalRecord.record_code == record_code
        )
    )

    version = db_session.scalar(
        select(RecordVersion).where(
            RecordVersion.medical_record_id == record.id,
            RecordVersion.version_number == 1,
        )
    )

    version.snapshot_checksum = "0" * 64

    db_session.commit()

    response = finalize(
        clinical_client,
        draft_record,
    )

    assert response.status_code == 409


def test_finalization_audit(
    clinical_client,
    draft_record,
    db_session,
):

    response = finalize(
        clinical_client,
        draft_record,
    )

    assert response.status_code == 200

    record = db_session.scalar(
        select(MedicalRecord).where(
            MedicalRecord.record_code
            == response.json()["record_code"]
        )
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "medical_record_finalized",
            AuditLog.resource_id == record.id,
            AuditLog.resource_type == "medical_record",
        )
    )

    assert audit is not None
    assert audit.outcome == "success"


def test_finalization_requires_csrf(
    clinical_client,
    draft_record,
):

    response = clinical_client.post(
        f"{draft_record}/finalize",
        headers={"X-CSRF-Token": "invalid"},
        json={
            "expected_version": 1,
            "change_reason": "Clinical review",
        },
    )

    assert response.status_code == 403


def test_finalization_rolls_back_on_audit_failure(
    clinical_client,
    draft_record,
    monkeypatch,
):

    from app.services import clinical_transaction_service

    def fail_audit(*args, **kwargs):
        raise RuntimeError("Simulated audit failure")

    with monkeypatch.context() as patch:

        patch.setattr(
            clinical_transaction_service,
            "audit_clinical_operation",
            fail_audit,
        )

        with pytest.raises(
            RuntimeError,
            match="Simulated audit failure",
        ):
            finalize(clinical_client, draft_record)

    response = clinical_client.get(draft_record)

    assert response.status_code == 200

    record = response.json()

    assert record["status"] == "draft"
    assert record["version_number"] == 1

    versions = clinical_client.get(
        f"{draft_record}/versions"
    ).json()

    assert len(versions) == 1