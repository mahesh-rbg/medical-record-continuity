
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
    VitalSign,
    Prescription,
    LabReport,
    MedicalDocument,
    Referral,
    FollowUp,
    Appointment,
    PatientAllergy,
)

from app.schemas.clinical_visit import (
    CreateVisitRequest,
    UpdateVisitRequest,
    CancelVisitRequest,
    ClinicalVisitResponse,
)


# ==========================================
# Exceptions
# ==========================================


class ClinicalVisitError(ValueError):
    pass


class ClinicalVisitNotFound(ClinicalVisitError):
    pass


class ClinicalVisitConflict(ClinicalVisitError):
    pass


# ==========================================
# Response mapping
# ==========================================


def serialize_visit(
    visit: HospitalVisit,
    context: ClinicalContext,
) -> ClinicalVisitResponse:

    return ClinicalVisitResponse(
        visit_code=visit.visit_code,

        patient_code=context.patient.patient_code,
        patient_name=context.patient.full_name,

        doctor_code=context.doctor.doctor_code,
        doctor_name=context.doctor.full_name,

        hospital_id=context.hospital.id,
        hospital_name=context.hospital.name,

        visit_date=visit.visit_date,
        visit_type=visit.visit_type,
        chief_complaint=visit.chief_complaint,

        status=visit.status,

        completed_at=visit.completed_at,

        cancellation_reason=(
            visit.cancellation_reason
        ),

        created_at=visit.created_at,
        updated_at=visit.updated_at,
    )


# ==========================================
# Ownership filters
# ==========================================


def visit_scope(
    context: ClinicalContext,
):
    return (
        HospitalVisit.patient_id
        == context.patient.id,

        HospitalVisit.doctor_id
        == context.doctor.id,

        HospitalVisit.hospital_id
        == context.hospital.id,
    )


# ==========================================
# Create visit
# ==========================================


def create_clinical_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    data: CreateVisitRequest,
) -> HospitalVisit:

    now = utc_now()

    visit = HospitalVisit(
        visit_code=(
            "VIS"
            + uuid4().hex[:24].upper()
        ),

        patient_id=context.patient.id,
        doctor_id=context.doctor.id,
        hospital_id=context.hospital.id,

        visit_date=now,
        visit_type=data.visit_type,

        chief_complaint=(
            data.chief_complaint
        ),

        status="in_progress",

        completed_at=None,
        cancellation_reason=None,

        created_at=now,
        updated_at=now,
    )

    db.add(visit)
    db.flush()

    return visit


# ==========================================
# List authorized consultations
# ==========================================


def list_clinical_visits(
    db: DBSession,
    *,
    context: ClinicalContext,
    offset: int = 0,
    limit: int = 20,
    status: str | None = None,
) -> list[HospitalVisit]:

    statement = select(
        HospitalVisit
    ).where(
        *visit_scope(context)
    )

    if status is not None:
        statement = statement.where(
            HospitalVisit.status == status
        )

    statement = (
        statement
        .order_by(
            HospitalVisit.visit_date.desc(),
            HospitalVisit.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    return list(
        db.scalars(statement).all()
    )


# ==========================================
# Retrieve owned visit
# ==========================================


def get_clinical_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    lock: bool = False,
) -> HospitalVisit:

    statement = (
        select(HospitalVisit)
        .where(
            *visit_scope(context),

            HospitalVisit.visit_code
            == visit_code,
        )
        .execution_options(
            populate_existing=True
        )
    )

    if lock:
        statement = (
            statement.with_for_update()
        )

    visit = db.scalar(statement)

    if visit is None:
        raise ClinicalVisitNotFound(
            "Consultation not found."
        )

    return visit


# ==========================================
# Require editable visit
# ==========================================


def require_editable_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
) -> HospitalVisit:

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status != "in_progress":
        raise ClinicalVisitConflict(
            "Only in-progress consultations "
            "can be modified."
        )

    return visit


# ==========================================
# Protect finalized clinical reports
# ==========================================


def ensure_record_not_finalized(
    db: DBSession,
    visit: HospitalVisit,
) -> None:

    record = db.scalar(
        select(MedicalRecord)
        .where(
            MedicalRecord.visit_id
            == visit.id
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    if (
        record is not None
        and record.status != "draft"
    ):
        raise ClinicalVisitConflict(
            "The consultation has a "
            "finalized clinical report."
        )


# ==========================================
# Update consultation
# ==========================================


def update_clinical_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: UpdateVisitRequest,
) -> HospitalVisit:

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(
        db,
        visit,
    )

    visit.visit_type = data.visit_type

    visit.chief_complaint = (
        data.chief_complaint
    )

    visit.updated_at = utc_now()

    db.flush()

    return visit


# ==========================================
# Detect linked clinical data
# ==========================================


def visit_has_clinical_data(
    db: DBSession,
    visit_id: int,
) -> bool:

    linked_models = (
        (
            MedicalRecord,
            MedicalRecord.visit_id,
        ),
        (
            VitalSign,
            VitalSign.visit_id,
        ),
        (
            Prescription,
            Prescription.visit_id,
        ),
        (
            LabReport,
            LabReport.visit_id,
        ),
        (
            MedicalDocument,
            MedicalDocument.visit_id,
        ),
        (
            Referral,
            Referral.source_visit_id,
        ),
        (
            Referral,
            Referral.completed_visit_id,
        ),
        (
            FollowUp,
            FollowUp.source_visit_id,
        ),
        (
            FollowUp,
            FollowUp.completed_visit_id,
        ),
        (
            Appointment,
            Appointment.completed_visit_id,
        ),
        (
            PatientAllergy,
            PatientAllergy.source_visit_id,
        ),
    )

    for model, foreign_key in linked_models:

        existing_id = db.scalar(
            select(model.id)
            .where(
                foreign_key == visit_id
            )
            .limit(1)
            .with_for_update()
        )

        if existing_id is not None:
            return True

    return False


# ==========================================
# Cancel unused consultation
# ==========================================


def cancel_clinical_visit(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: CancelVisitRequest,
) -> HospitalVisit:

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    if visit_has_clinical_data(
        db,
        visit.id,
    ):
        raise ClinicalVisitConflict(
            "A consultation containing clinical "
            "data cannot be cancelled through "
            "this operation."
        )

    visit.status = "cancelled"

    visit.cancellation_reason = (
        data.cancellation_reason
    )

    visit.completed_at = None
    visit.updated_at = utc_now()

    db.flush()

    return visit
