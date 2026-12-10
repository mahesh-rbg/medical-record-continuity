import json
from hashlib import sha256
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.medical_document import MedicalDocument
from app.models.record_version import RecordVersion
from app.models.audit_log import AuditLog

from tests.test_authentication_models import (
    utc_now,
    save,
    assert_rejected,
    access_context,
    build_grant,
)

from tests.test_clinical_models import (
    clinical_context,
    clinical_visit,
    build_record,
)

from tests.test_prescription_lab_models import (
    build_prescription,
    build_lab_report,
)


# ==================================================
# TEST DATA HELPERS
# ==================================================


def build_document(visit, number=1, **overrides):
    filename = f"test_document_{number:06d}.pdf"

    content = f"Fictional document {number}".encode("utf-8")

    values = {
        "document_code": f"TESTDOCFILE{number:06d}",
        "visit_id": visit.id,
        "uploaded_by_doctor_id": visit.doctor_id,
        "document_type": "medical_report",
        "title": f"Test Medical Document {number}",
        "description": "Fictional document metadata",
        "original_filename": "medical_report.pdf",
        "stored_filename": filename,
        "storage_path": f"test-storage/{filename}",
        "mime_type": "application/pdf",
        "file_size_bytes": len(content),
        "checksum_sha256": sha256(content).hexdigest(),
        "uploaded_at": utc_now(),
        "is_archived": False,
    }

    values.update(overrides)

    return MedicalDocument(**values)


def calculate_snapshot_checksum(snapshot):
    serialized = json.dumps(
        snapshot,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def build_record_version(
    record,
    doctor_id,
    version_number=1,
    **overrides,
):
    snapshot = {
        "record_code": record.record_code,
        "version_number": version_number,
        "status": record.status,
        "clinical_notes": record.clinical_notes,
        "treatment_plan": record.treatment_plan,
    }

    values = {
        "medical_record_id": record.id,
        "version_number": version_number,
        "changed_by_doctor_id": doctor_id,
        "change_type": "created",
        "change_reason": "Fictional version history",
        "snapshot_data": snapshot,
        "snapshot_checksum": (
            calculate_snapshot_checksum(snapshot)
        ),
    }

    values.update(overrides)

    return RecordVersion(**values)


def build_audit_log(**overrides):
    values = {
        "actor_type": "system",
        "actor_patient_id": None,
        "actor_doctor_id": None,
        "action": "TEST_EVENT",
        "outcome": "success",
        "description": "Fictional audit event",
        "ip_address": "127.0.0.1",
        "user_agent": "Pytest",
        "request_id": str(uuid4()),
        "event_metadata": {
            "environment": "testing",
            "fictional_data": True,
        },
    }

    values.update(overrides)

    return AuditLog(**values)


@pytest.fixture
def medical_record(db_session, clinical_visit):
    return save(
        db_session,
        build_record(clinical_visit),
    )


@pytest.fixture
def document_record(db_session, clinical_visit):
    return save(
        db_session,
        build_document(clinical_visit),
    )


# ==================================================
# MEDICAL DOCUMENT TESTS — 14 TESTS
# ==================================================


def test_create_medical_document(
    db_session,
    clinical_visit,
):
    document = save(
        db_session,
        build_document(clinical_visit),
    )

    db_session.refresh(document)

    assert document.id is not None
    assert document.visit_id == clinical_visit.id
    assert document.document_type == "medical_report"
    assert document.mime_type == "application/pdf"
    assert document.file_size_bytes > 0
    assert len(document.checksum_sha256) == 64
    assert document.is_archived is False


def test_retrieve_medical_document(
    db_session,
    document_record,
):
    result = db_session.execute(
        select(MedicalDocument).where(
            MedicalDocument.document_code
            == document_record.document_code
        )
    ).scalar_one()

    assert result.id == document_record.id
    assert result.storage_path == document_record.storage_path


def test_multiple_documents_per_visit(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_document(clinical_visit, number=1),
    )

    save(
        db_session,
        build_document(clinical_visit, number=2),
    )

    documents = db_session.execute(
        select(MedicalDocument).where(
            MedicalDocument.visit_id == clinical_visit.id
        )
    ).scalars().all()

    assert len(documents) == 2


def test_document_linked_to_medical_record(
    db_session,
    clinical_visit,
    medical_record,
):
    document = save(
        db_session,
        build_document(
            clinical_visit,
            medical_record_id=medical_record.id,
        ),
    )

    assert document.medical_record_id == medical_record.id
    assert document.visit_id == medical_record.visit_id


def test_document_linked_to_prescription(
    db_session,
    clinical_visit,
):
    prescription = save(
        db_session,
        build_prescription(clinical_visit),
    )

    document = save(
        db_session,
        build_document(
            clinical_visit,
            document_type="prescription",
            prescription_id=prescription.id,
        ),
    )

    assert document.prescription_id == prescription.id
    assert document.document_type == "prescription"


def test_document_linked_to_lab_report(
    db_session,
    clinical_visit,
):
    report = save(
        db_session,
        build_lab_report(clinical_visit),
    )

    document = save(
        db_session,
        build_document(
            clinical_visit,
            document_type="lab_report",
            lab_report_id=report.id,
        ),
    )

    assert document.lab_report_id == report.id
    assert document.document_type == "lab_report"


@pytest.mark.parametrize(
    "field,constraint",
    [
        (
            "document_code",
            "uq_medical_documents_document_code",
        ),
        (
            "storage_path",
            "uq_medical_documents_storage_path",
        ),
        (
            "stored_filename",
            "uq_medical_documents_stored_filename",
        ),
    ],
)
def test_duplicate_document_value(
    db_session,
    clinical_visit,
    document_record,
    field,
    constraint,
):
    duplicate = build_document(
        clinical_visit,
        number=2,
        **{
            field: getattr(document_record, field),
        },
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        constraint,
    )


def test_archive_medical_document(
    db_session,
    document_record,
):
    document_record.is_archived = True
    document_record.archived_at = utc_now()
    document_record.archive_reason = (
        "Fictional archive reason"
    )

    db_session.flush()
    db_session.refresh(document_record)

    assert document_record.is_archived is True
    assert document_record.archived_at is not None

    assert db_session.get(
        MedicalDocument,
        document_record.id,
    ) is not None


@pytest.mark.parametrize(
    "overrides,constraint",
    [
        (
            {"file_size_bytes": 0},
            "ck_medical_documents_valid_file_size",
        ),
        (
            {"document_type": "invalid_type"},
            "ck_medical_documents_valid_document_type",
        ),
        (
            {
                "is_archived": True,
                "archived_at": None,
            },
            "ck_medical_documents_valid_archive_state",
        ),
    ],
)
def test_invalid_document_value(
    db_session,
    clinical_visit,
    overrides,
    constraint,
):
    document = build_document(
        clinical_visit,
        **overrides,
    )

    assert_rejected(
        db_session,
        document,
        3819,
        constraint,
    )


def test_invalid_document_visit(
    db_session,
    clinical_visit,
):
    document = build_document(
        clinical_visit,
        visit_id=-1,
    )

    assert_rejected(
        db_session,
        document,
        1452,
        "fk_medical_documents_visit_id_hospital_visits",
    )


# ==================================================
# RECORD VERSION TESTS — 9 TESTS
# ==================================================


def test_create_record_version(
    db_session,
    clinical_visit,
    medical_record,
):
    version = save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
        ),
    )

    db_session.refresh(version)

    assert version.id is not None
    assert version.medical_record_id == medical_record.id
    assert version.version_number == 1
    assert version.change_type == "created"
    assert isinstance(version.snapshot_data, dict)


def test_retrieve_record_version(
    db_session,
    clinical_visit,
    medical_record,
):
    version = save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
        ),
    )

    result = db_session.execute(
        select(RecordVersion).where(
            RecordVersion.medical_record_id
            == medical_record.id
        )
    ).scalar_one()

    assert result.id == version.id


def test_snapshot_checksum(
    db_session,
    clinical_visit,
    medical_record,
):
    version = save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
        ),
    )

    db_session.refresh(version)

    expected = calculate_snapshot_checksum(
        version.snapshot_data
    )

    assert len(version.snapshot_checksum) == 64
    assert version.snapshot_checksum == expected


def test_multiple_record_versions(
    db_session,
    clinical_visit,
    medical_record,
):
    save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
            version_number=1,
        ),
    )

    medical_record.version_number = 2
    medical_record.clinical_notes = "Updated fictional notes"

    db_session.flush()

    save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
            version_number=2,
            change_type="updated",
        ),
    )

    versions = db_session.execute(
        select(RecordVersion)
        .where(
            RecordVersion.medical_record_id
            == medical_record.id
        )
        .order_by(RecordVersion.version_number)
    ).scalars().all()

    assert len(versions) == 2
    assert versions[0].version_number == 1
    assert versions[1].version_number == 2


def test_previous_snapshot_preserved(
    db_session,
    clinical_visit,
    medical_record,
):
    original_notes = medical_record.clinical_notes

    first_version = save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
        ),
    )

    medical_record.clinical_notes = (
        "New fictional clinical notes"
    )

    medical_record.version_number = 2

    db_session.flush()

    second_version = save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
            version_number=2,
            change_type="updated",
        ),
    )

    db_session.refresh(first_version)
    db_session.refresh(second_version)

    assert (
        first_version.snapshot_data["clinical_notes"]
        == original_notes
    )

    assert (
        second_version.snapshot_data["clinical_notes"]
        == "New fictional clinical notes"
    )

    assert (
        first_version.snapshot_checksum
        != second_version.snapshot_checksum
    )


def test_duplicate_record_version(
    db_session,
    clinical_visit,
    medical_record,
):
    save(
        db_session,
        build_record_version(
            medical_record,
            clinical_visit.doctor_id,
        ),
    )

    duplicate = build_record_version(
        medical_record,
        clinical_visit.doctor_id,
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_record_versions_record_version",
    )


def test_invalid_record_version_number(
    db_session,
    clinical_visit,
    medical_record,
):
    version = build_record_version(
        medical_record,
        clinical_visit.doctor_id,
        version_number=0,
    )

    assert_rejected(
        db_session,
        version,
        3819,
        "ck_record_versions_valid_version_number",
    )


def test_invalid_record_change_type(
    db_session,
    clinical_visit,
    medical_record,
):
    version = build_record_version(
        medical_record,
        clinical_visit.doctor_id,
        change_type="invalid_change",
    )

    assert_rejected(
        db_session,
        version,
        3819,
        "ck_record_versions_valid_change_type",
    )


def test_invalid_version_medical_record(
    db_session,
    clinical_visit,
    medical_record,
):
    version = build_record_version(
        medical_record,
        clinical_visit.doctor_id,
        medical_record_id=-1,
    )

    assert_rejected(
        db_session,
        version,
        1452,
        "fk_record_versions_medical_record_id_medical_records",
    )


# ==================================================
# AUDIT LOG TESTS — 15 TESTS
# ==================================================


def test_create_patient_audit_log(
    db_session,
    clinical_context,
):
    patient = clinical_context["patient"]

    log = save(
        db_session,
        build_audit_log(
            actor_type="patient",
            actor_patient_id=patient.id,
            target_patient_id=patient.id,
            action="PATIENT_LOGIN",
        ),
    )

    assert log.id is not None
    assert log.actor_type == "patient"
    assert log.actor_patient_id == patient.id
    assert log.actor_doctor_id is None


def test_create_doctor_audit_log(
    db_session,
    clinical_context,
):
    log = save(
        db_session,
        build_audit_log(
            actor_type="doctor",
            actor_doctor_id=clinical_context["doctor"].id,
            target_patient_id=clinical_context["patient"].id,
            hospital_id=clinical_context["hospital"].id,
            action="VIEW_MEDICAL_RECORD",
        ),
    )

    assert log.actor_type == "doctor"
    assert log.actor_doctor_id is not None
    assert log.actor_patient_id is None


def test_create_system_audit_log(db_session):
    log = save(
        db_session,
        build_audit_log(
            actor_type="system",
            action="SYSTEM_EVENT",
        ),
    )

    assert log.actor_type == "system"
    assert log.actor_patient_id is None
    assert log.actor_doctor_id is None


def test_create_anonymous_audit_log(db_session):
    log = save(
        db_session,
        build_audit_log(
            actor_type="anonymous",
            action="LOGIN_ATTEMPT",
            outcome="failure",
        ),
    )

    assert log.actor_type == "anonymous"
    assert log.outcome == "failure"


def test_denied_access_audit_log(
    db_session,
    clinical_context,
):
    log = save(
        db_session,
        build_audit_log(
            actor_type="doctor",
            actor_doctor_id=clinical_context["doctor"].id,
            target_patient_id=clinical_context["patient"].id,
            action="PATIENT_ACCESS",
            outcome="denied",
        ),
    )

    assert log.outcome == "denied"
    assert log.action == "PATIENT_ACCESS"


def test_audit_event_metadata(db_session):
    metadata = {
        "verification_method": "otp",
        "fictional_data": True,
        "attempt_number": 1,
    }

    log = save(
        db_session,
        build_audit_log(
            event_metadata=metadata,
        ),
    )

    db_session.refresh(log)

    assert isinstance(log.event_metadata, dict)
    assert log.event_metadata == metadata


def test_audit_log_linked_to_session(
    db_session,
    access_context,
):
    log = save(
        db_session,
        build_audit_log(
            actor_type="doctor",
            actor_doctor_id=access_context["doctor"].id,
            session_id=access_context["session"].id,
            action="DOCTOR_LOGIN",
        ),
    )

    assert log.session_id == access_context["session"].id


def test_audit_log_linked_to_access_grant(
    db_session,
    access_context,
):
    grant = save(
        db_session,
        build_grant(access_context),
    )

    log = save(
        db_session,
        build_audit_log(
            actor_type="doctor",
            actor_doctor_id=access_context["doctor"].id,
            target_patient_id=access_context["patient"].id,
            hospital_id=access_context["hospital"].id,
            session_id=access_context["session"].id,
            access_grant_id=grant.id,
            action="PATIENT_ACCESS_GRANTED",
        ),
    )

    assert log.access_grant_id == grant.id
    assert log.target_patient_id == grant.patient_id


def test_retrieve_patient_audit_history(
    db_session,
    clinical_context,
):
    patient_id = clinical_context["patient"].id
    doctor_id = clinical_context["doctor"].id

    for action in [
        "VIEW_MEDICAL_RECORD",
        "CREATE_MEDICAL_RECORD",
    ]:
        save(
            db_session,
            build_audit_log(
                actor_type="doctor",
                actor_doctor_id=doctor_id,
                target_patient_id=patient_id,
                action=action,
            ),
        )

    logs = db_session.execute(
        select(AuditLog).where(
            AuditLog.target_patient_id == patient_id
        )
    ).scalars().all()

    assert len(logs) == 2

    assert {log.action for log in logs} == {
        "VIEW_MEDICAL_RECORD",
        "CREATE_MEDICAL_RECORD",
    }


def test_patient_actor_without_patient_id(db_session):
    log = build_audit_log(
        actor_type="patient",
        actor_patient_id=None,
    )

    assert_rejected(
        db_session,
        log,
        3819,
        "ck_audit_logs_valid_audit_actor",
    )


def test_doctor_actor_without_doctor_id(db_session):
    log = build_audit_log(
        actor_type="doctor",
        actor_doctor_id=None,
    )

    assert_rejected(
        db_session,
        log,
        3819,
        "ck_audit_logs_valid_audit_actor",
    )


def test_audit_actor_with_both_ids(
    db_session,
    clinical_context,
):
    log = build_audit_log(
        actor_type="doctor",
        actor_doctor_id=clinical_context["doctor"].id,
        actor_patient_id=clinical_context["patient"].id,
    )

    assert_rejected(
        db_session,
        log,
        3819,
        "ck_audit_logs_valid_audit_actor",
    )


def test_invalid_audit_actor_type(db_session):
    log = build_audit_log(
        actor_type="invalid_actor",
    )

    assert_rejected(
        db_session,
        log,
        3819,
        "ck_audit_logs_valid_audit_actor",
    )


def test_invalid_audit_outcome(db_session):
    log = build_audit_log(
        outcome="invalid_outcome",
    )

    assert_rejected(
        db_session,
        log,
        3819,
        "ck_audit_logs_valid_audit_outcome",
    )


def test_invalid_audit_target_patient(db_session):
    log = build_audit_log(
        target_patient_id=-1,
    )

    assert_rejected(
        db_session,
        log,
        1452,
        "fk_audit_logs_target_patient_id_patients",
    )