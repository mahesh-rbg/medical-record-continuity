
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.clinical import (
    ClinicalContext,
)

from app.models import (
    HospitalVisit,
    MedicalRecord,
)

from app.schemas.clinical_record import (
    CLINICAL_RECORD_FIELDS,
    CreateMedicalRecordRequest,
    UpdateMedicalRecordRequest,
    ClinicalMedicalRecordResponse,
)

from app.services.clinical_visit_service import (
    ClinicalVisitNotFound,
    ClinicalVisitConflict,
    get_clinical_visit,
    require_editable_visit,
)

from app.services.record_version_service import (
    create_record_version,
)


def find_visit_record(
    db: DBSession,
    visit_id: int,
) -> MedicalRecord | None:

    statement = (
        select(MedicalRecord)
        .where(
            MedicalRecord.visit_id
            == visit_id
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    return db.scalar(statement)


def serialize_medical_record(
    record: MedicalRecord,
    visit: HospitalVisit,
    context: ClinicalContext,
) -> ClinicalMedicalRecordResponse:

    clinical_fields = {
        field: getattr(record, field)
        for field in CLINICAL_RECORD_FIELDS
    }

    return ClinicalMedicalRecordResponse(
        record_code=record.record_code,
        visit_code=visit.visit_code,

        doctor_code=context.doctor.doctor_code,
        doctor_name=context.doctor.full_name,

        hospital_code=(
            context.hospital.hospital_code
        ),

        hospital_name=context.hospital.name,

        status=record.status,

        version_number=(
            record.version_number
        ),

        finalized_at=record.finalized_at,

        is_archived=record.is_archived,
        archived_at=record.archived_at,

        created_at=record.created_at,
        updated_at=record.updated_at,

        **clinical_fields,
    )


# ==========================================
# Create draft
# ==========================================


def create_medical_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: CreateMedicalRecordRequest,
) -> tuple[
    ClinicalMedicalRecordResponse,
    int,
]:

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    existing = find_visit_record(
        db,
        visit.id,
    )

    if existing is not None:
        raise ClinicalVisitConflict(
            "A medical record already exists "
            "for this consultation."
        )

    now = utc_now()

    record = MedicalRecord(
        record_code=(
            "REC"
            + uuid4().hex[:24].upper()
        ),

        visit_id=visit.id,

        status="draft",
        version_number=1,

        finalized_at=None,
        finalized_by_doctor_id=None,

        is_archived=False,
        archived_at=None,

        created_at=now,
        updated_at=now,

        **data.model_dump(),
    )

    db.add(record)
    db.flush()
    db.refresh(record)

    create_record_version(
        db,
        record=record,
        doctor_id=context.doctor.id,
        change_type="created",
        change_reason="Initial draft creation",
    )

    return (
        serialize_medical_record(
            record,
            visit,
            context,
        ),
        record.id,
    )


# ==========================================
# Retrieve record
# ==========================================


def get_medical_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
) -> tuple[
    ClinicalMedicalRecordResponse,
    int,
]:

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Cancelled consultation is unavailable "
            "for clinical documentation."
        )

    record = find_visit_record(
        db,
        visit.id,
    )

    if record is None:
        raise ClinicalVisitNotFound(
            "Medical record not found."
        )

    return (
        serialize_medical_record(
            record,
            visit,
            context,
        ),
        record.id,
    )


# ==========================================
# Update draft
# ==========================================


def update_medical_record(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: UpdateMedicalRecordRequest,
) -> tuple[
    ClinicalMedicalRecordResponse,
    int,
]:

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    record = find_visit_record(
        db,
        visit.id,
    )

    if record is None:
        raise ClinicalVisitNotFound(
            "Medical record not found."
        )

    if record.is_archived:
        raise ClinicalVisitConflict(
            "Archived records cannot be edited."
        )

    if record.status != "draft":
        raise ClinicalVisitConflict(
            "Only draft records can be edited."
        )

    if (
        record.version_number
        != data.expected_version
    ):
        raise ClinicalVisitConflict(
            "The record has changed. "
            "Refresh before editing again."
        )

    updates = data.model_dump(
        exclude_unset=True,
        exclude={
            "expected_version",
            "change_reason",
        },
    )

    changed_fields = {
        field: value
        for field, value in updates.items()
        if getattr(record, field) != value
    }

    if not changed_fields:
        raise ClinicalVisitConflict(
            "No clinical changes were supplied."
        )

    if record.version_number >= 2147483647:
        raise ClinicalVisitConflict(
            "Record version limit reached."
        )

    for field, value in changed_fields.items():

        setattr(
            record,
            field,
            value,
        )

    record.version_number += 1
    record.updated_at = utc_now()

    db.flush()
    db.refresh(record)

    create_record_version(
        db,
        record=record,
        doctor_id=context.doctor.id,
        change_type="updated",
        change_reason=data.change_reason,
    )

    return (
        serialize_medical_record(
            record,
            visit,
            context,
        ),
        record.id,
    )
