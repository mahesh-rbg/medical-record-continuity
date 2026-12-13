from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.clinical import ClinicalContext

from app.models import (
    MedicalRecord,
    Prescription,
    RecordVersion,
    Doctor,
)

from app.schemas.clinical_record import (
    CLINICAL_RECORD_FIELDS,
    FinalizeMedicalRecordRequest,
    AmendMedicalRecordRequest,
    RecordVersionResponse,
)

from app.services.clinical_visit_service import (
    ClinicalVisitConflict,
    ClinicalVisitNotFound,
    get_clinical_visit,
    require_editable_visit,
    serialize_visit,
)

from app.services.clinical_record_service import (
    find_visit_record,
    serialize_medical_record,
)

from app.services.record_version_service import (
    create_record_version,
    calculate_snapshot_checksum,
)


MAX_RECORD_VERSION = 2147483647


def require_existing_record(db, visit):

    record = find_visit_record(db, visit.id)

    if record is None:
        raise ClinicalVisitNotFound(
            "Medical record not found."
        )

    if record.is_archived:
        raise ClinicalVisitConflict(
            "Archived records cannot be modified."
        )

    return record


def validate_expected_version(record, expected_version):

    if record.version_number != expected_version:
        raise ClinicalVisitConflict(
            "The record has changed. Refresh before continuing."
        )

    if record.version_number >= MAX_RECORD_VERSION:
        raise ClinicalVisitConflict(
            "Record version limit reached."
        )


def validate_required_clinical_fields(record):

    if not (record.final_diagnosis or "").strip():
        raise ClinicalVisitConflict(
            "Final diagnosis is required."
        )

    if not (record.treatment_plan or "").strip():
        raise ClinicalVisitConflict(
            "Treatment plan is required."
        )


def ensure_no_draft_prescriptions(db, visit_id):

    draft_id = db.scalar(
        select(Prescription.id)
        .where(
            Prescription.visit_id == visit_id,
            Prescription.status == "draft",
        )
        .limit(1)
        .with_for_update()
    )

    if draft_id is not None:
        raise ClinicalVisitConflict(
            "Issue or cancel all draft prescriptions "
            "before finalizing the medical record."
        )


def ensure_current_snapshot(db, record):

    version = db.scalar(
        select(RecordVersion)
        .where(
            RecordVersion.medical_record_id == record.id,
            RecordVersion.version_number == record.version_number,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if version is None:
        raise ClinicalVisitConflict(
            "The current record has no version snapshot."
        )

    if (
        calculate_snapshot_checksum(version.snapshot_data)
        != version.snapshot_checksum
    ):
        raise ClinicalVisitConflict(
            "Record version integrity verification failed."
        )

    from app.services.record_version_service import (
        build_record_snapshot,
    )

    if (
        calculate_snapshot_checksum(
            build_record_snapshot(record)
        )
        != version.snapshot_checksum
    ):
        raise ClinicalVisitConflict(
            "The current record does not match its saved version."
        )


# ==========================================
# Finalize medical record
# ==========================================


def finalize_medical_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: FinalizeMedicalRecordRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    record = require_existing_record(db, visit)

    if record.status != "draft":
        raise ClinicalVisitConflict(
            "Only draft records can be finalized."
        )

    validate_expected_version(
        record,
        data.expected_version,
    )

    validate_required_clinical_fields(record)

    ensure_no_draft_prescriptions(db, visit.id)

    ensure_current_snapshot(db, record)

    now = utc_now()

    record.status = "finalized"
    record.finalized_at = now
    record.finalized_by_doctor_id = context.doctor.id

    record.version_number += 1
    record.updated_at = now

    db.flush()
    db.refresh(record)

    create_record_version(
        db,
        record=record,
        doctor_id=context.doctor.id,
        change_type="finalized",
        change_reason=data.change_reason,
    )

    return (
        serialize_medical_record(record, visit, context),
        record.id,
    )


# ==========================================
# Amend finalized medical record
# ==========================================


def amend_medical_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: AmendMedicalRecordRequest,
):

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status not in ("in_progress", "completed"):
        raise ClinicalVisitConflict(
            "This consultation cannot be amended."
        )

    record = require_existing_record(db, visit)

    if record.status not in ("finalized", "amended"):
        raise ClinicalVisitConflict(
            "Only finalized records can be amended."
        )

    if record.finalized_by_doctor_id != context.doctor.id:
        raise ClinicalVisitConflict(
            "Only the original finalizing doctor "
            "can amend this record."
        )

    validate_expected_version(
        record,
        data.expected_version,
    )

    ensure_current_snapshot(db, record)

    updates = {
        field: getattr(data, field)
        for field in CLINICAL_RECORD_FIELDS
        if field in data.model_fields_set
    }

    changed_fields = {
        field: value
        for field, value in updates.items()
        if getattr(record, field) != value
    }

    if not changed_fields:
        raise ClinicalVisitConflict(
            "No clinical changes were supplied."
        )

    for field, value in changed_fields.items():
        setattr(record, field, value)

    validate_required_clinical_fields(record)

    record.status = "amended"
    record.version_number += 1
    record.updated_at = utc_now()

    # Preserve the original finalization timestamp
    # and original finalizing doctor.

    db.flush()
    db.refresh(record)

    create_record_version(
        db,
        record=record,
        doctor_id=context.doctor.id,
        change_type="amended",
        change_reason=data.change_reason,
    )

    return (
        serialize_medical_record(record, visit, context),
        record.id,
    )


# ==========================================
# Complete consultation
# ==========================================


def complete_clinical_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    record = require_existing_record(db, visit)

    if record.status not in ("finalized", "amended"):
        raise ClinicalVisitConflict(
            "Finalize the medical record before "
            "completing the consultation."
        )

    validate_required_clinical_fields(record)

    ensure_no_draft_prescriptions(db, visit.id)

    ensure_current_snapshot(db, record)

    now = utc_now()

    visit.status = "completed"
    visit.completed_at = now
    visit.cancellation_reason = None
    visit.updated_at = now

    db.flush()
    db.refresh(visit)

    return (
        serialize_visit(visit, context),
        visit.id,
    )


# ==========================================
# Historical record versions
# ==========================================


def get_version_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
):

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Cancelled consultation is unavailable."
        )

    record = find_visit_record(db, visit.id)

    if record is None:
        raise ClinicalVisitNotFound(
            "Medical record not found."
        )

    return record


def serialize_record_version(version, doctor, record):

    # Internal database identifiers are excluded
    # from the public response.

    snapshot = {
        key: value
        for key, value in version.snapshot_data.items()
        if key in (
            *CLINICAL_RECORD_FIELDS,
            "record_code",
            "status",
            "version_number",
            "finalized_at",
            "is_archived",
            "archived_at",
            "created_at",
            "updated_at",
        )
    }

    return RecordVersionResponse(
        record_code=record.record_code,
        version_number=version.version_number,
        changed_by_doctor_code=doctor.doctor_code,
        changed_by_doctor_name=doctor.full_name,
        change_type=version.change_type,
        change_reason=version.change_reason,
        snapshot_data=snapshot,
        snapshot_checksum=version.snapshot_checksum,
        checksum_valid=(
            calculate_snapshot_checksum(
                version.snapshot_data
            ) == version.snapshot_checksum
        ),
        created_at=version.created_at,
    )


def list_record_versions(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    offset: int = 0,
    limit: int = 20,
):

    record = get_version_record(
        db,
        context=context,
        visit_code=visit_code,
    )

    rows = db.execute(
        select(RecordVersion, Doctor)
        .join(
            Doctor,
            Doctor.id == RecordVersion.changed_by_doctor_id,
        )
        .where(
            RecordVersion.medical_record_id == record.id
        )
        .order_by(RecordVersion.version_number.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return (
        [
            serialize_record_version(version, doctor, record)
            for version, doctor in rows
        ],
        record.id,
    )


def get_record_version(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    version_number: int,
):

    record = get_version_record(
        db,
        context=context,
        visit_code=visit_code,
    )

    row = db.execute(
        select(RecordVersion, Doctor)
        .join(
            Doctor,
            Doctor.id == RecordVersion.changed_by_doctor_id,
        )
        .where(
            RecordVersion.medical_record_id == record.id,
            RecordVersion.version_number == version_number,
        )
    ).one_or_none()

    if row is None:
        raise ClinicalVisitNotFound(
            "Record version not found."
        )

    version, doctor = row

    return (
        serialize_record_version(version, doctor, record),
        record.id,
    )