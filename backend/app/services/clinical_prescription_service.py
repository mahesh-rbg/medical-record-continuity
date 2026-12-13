
from uuid import uuid4

from sqlalchemy import select, delete
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.clinical import (
    ClinicalContext,
)

from app.models import (
    HospitalVisit,
    Prescription,
    PrescriptionItem,
)

from app.schemas.clinical_prescription import (
    CreatePrescriptionRequest,
    UpdatePrescriptionRequest,
    IssuePrescriptionRequest,
    CancelPrescriptionRequest,
    ClinicalPrescriptionResponse,
    ClinicalPrescriptionItemResponse,
)

from app.services.clinical_visit_service import (
    ClinicalVisitNotFound,
    ClinicalVisitConflict,
    get_clinical_visit,
    require_editable_visit,
    ensure_record_not_finalized,
)

from app.services.record_version_service import (
    calculate_snapshot_checksum,
    serialize_timestamp,
)


def get_prescription_items(
    db: DBSession,
    prescription_id: int,
):

    statement = (
        select(PrescriptionItem)
        .where(
            PrescriptionItem.prescription_id
            == prescription_id
        )
        .order_by(
            PrescriptionItem.line_number
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    return list(
        db.scalars(statement).all()
    )


def find_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit: HospitalVisit,
    prescription_code: str,
):

    statement = (
        select(Prescription)
        .where(
            Prescription.visit_id
            == visit.id,

            Prescription.prescription_code
            == prescription_code,

            Prescription.prescribed_by_doctor_id
            == context.doctor.id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    prescription = db.scalar(statement)

    if prescription is None:
        raise ClinicalVisitNotFound(
            "Prescription not found."
        )

    return prescription


def serialize_prescription(
    db: DBSession,
    *,
    prescription: Prescription,
    visit: HospitalVisit,
    context: ClinicalContext,
):

    items = [
        ClinicalPrescriptionItemResponse
        .model_validate(item)

        for item in get_prescription_items(
            db,
            prescription.id,
        )
    ]

    revision = calculate_snapshot_checksum(
        {
            "prescription_code":
                prescription.prescription_code,

            "status":
                prescription.status,

            "general_instructions":
                prescription.general_instructions,

            "issued_at":
                serialize_timestamp(
                    prescription.issued_at
                ),

            "cancelled_at":
                serialize_timestamp(
                    prescription.cancelled_at
                ),

            "cancellation_reason":
                prescription.cancellation_reason,

            "updated_at":
                serialize_timestamp(
                    prescription.updated_at
                ),

            "items": [
                item.model_dump(mode="json")
                for item in items
            ],
        }
    )

    return ClinicalPrescriptionResponse(
        prescription_code=(
            prescription.prescription_code
        ),

        visit_code=visit.visit_code,

        doctor_code=context.doctor.doctor_code,
        doctor_name=context.doctor.full_name,

        hospital_code=(
            context.hospital.hospital_code
        ),

        hospital_name=context.hospital.name,

        prescription_date=(
            prescription.prescription_date
        ),

        general_instructions=(
            prescription.general_instructions
        ),

        status=prescription.status,

        issued_at=prescription.issued_at,
        cancelled_at=prescription.cancelled_at,

        cancellation_reason=(
            prescription.cancellation_reason
        ),

        created_at=prescription.created_at,
        updated_at=prescription.updated_at,

        revision=revision,
        items=items,
    )


def validate_revision(
    current: ClinicalPrescriptionResponse,
    expected_revision: str,
):

    if current.revision != expected_revision:

        raise ClinicalVisitConflict(
            "Prescription has changed. "
            "Refresh before continuing."
        )


def add_prescription_items(
    db: DBSession,
    *,
    prescription_id: int,
    items,
):

    for line_number, item in enumerate(
        items,
        start=1,
    ):

        db.add(
            PrescriptionItem(
                prescription_id=prescription_id,

                line_number=line_number,

                **item.model_dump(),
            )
        )

    db.flush()


# ==========================================
# Create prescription
# ==========================================


def create_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: CreatePrescriptionRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(db, visit)

    now = utc_now()

    prescription = Prescription(
        prescription_code=(
            "PRE"
            + uuid4().hex[:24].upper()
        ),

        visit_id=visit.id,

        prescribed_by_doctor_id=(
            context.doctor.id
        ),

        prescription_date=now,

        general_instructions=(
            data.general_instructions
        ),

        status="draft",

        issued_at=None,
        cancelled_at=None,
        cancellation_reason=None,

        created_at=now,
        updated_at=now,
    )

    db.add(prescription)
    db.flush()

    add_prescription_items(
        db,
        prescription_id=prescription.id,
        items=data.items,
    )

    db.refresh(prescription)

    return (
        serialize_prescription(
            db,
            prescription=prescription,
            visit=visit,
            context=context,
        ),
        prescription.id,
    )


# ==========================================
# List prescriptions
# ==========================================


def list_prescriptions(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    offset: int = 0,
    limit: int = 20,
):

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Consultation is cancelled."
        )

    statement = (
        select(Prescription)
        .where(
            Prescription.visit_id
            == visit.id,

            Prescription.prescribed_by_doctor_id
            == context.doctor.id,
        )
        .order_by(
            Prescription.prescription_date.desc(),
            Prescription.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    prescriptions = list(
        db.scalars(statement).all()
    )

    return (
        [
            serialize_prescription(
                db,
                prescription=prescription,
                visit=visit,
                context=context,
            )

            for prescription in prescriptions
        ],
        None,
    )


# ==========================================
# Retrieve prescription
# ==========================================


def get_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    prescription_code: str,
):

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Consultation is cancelled."
        )

    prescription = find_prescription(
        db,
        context=context,
        visit=visit,
        prescription_code=prescription_code,
    )

    return (
        serialize_prescription(
            db,
            prescription=prescription,
            visit=visit,
            context=context,
        ),
        prescription.id,
    )


# ==========================================
# Update draft
# ==========================================


def update_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    prescription_code: str,
    data: UpdatePrescriptionRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(db, visit)

    prescription = find_prescription(
        db,
        context=context,
        visit=visit,
        prescription_code=prescription_code,
    )

    if prescription.status != "draft":

        raise ClinicalVisitConflict(
            "Only draft prescriptions "
            "can be edited."
        )

    current = serialize_prescription(
        db,
        prescription=prescription,
        visit=visit,
        context=context,
    )

    validate_revision(
        current,
        data.expected_revision,
    )

    existing_items = [
        item.model_dump(
            exclude={"line_number"},
        )
        for item in current.items
    ]

    requested_items = [
        item.model_dump()
        for item in data.items
    ]

    if (
        existing_items == requested_items
        and prescription.general_instructions
        == data.general_instructions
    ):
        raise ClinicalVisitConflict(
            "No prescription changes supplied."
        )

    # Replace editable draft medicine lines.
    # Issued or cancelled lines are never removed.

    db.execute(
        delete(PrescriptionItem).where(
            PrescriptionItem.prescription_id
            == prescription.id
        )
    )

    db.flush()

    add_prescription_items(
        db,
        prescription_id=prescription.id,
        items=data.items,
    )

    prescription.general_instructions = (
        data.general_instructions
    )

    prescription.updated_at = utc_now()

    db.flush()
    db.refresh(prescription)

    return (
        serialize_prescription(
            db,
            prescription=prescription,
            visit=visit,
            context=context,
        ),
        prescription.id,
    )


# ==========================================
# Issue prescription
# ==========================================


def issue_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    prescription_code: str,
    data: IssuePrescriptionRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(db, visit)

    prescription = find_prescription(
        db,
        context=context,
        visit=visit,
        prescription_code=prescription_code,
    )

    if prescription.status != "draft":
        raise ClinicalVisitConflict(
            "Only draft prescriptions "
            "can be issued."
        )

    current = serialize_prescription(
        db,
        prescription=prescription,
        visit=visit,
        context=context,
    )

    validate_revision(
        current,
        data.expected_revision,
    )

    if not current.items:
        raise ClinicalVisitConflict(
            "At least one medicine is required."
        )

    now = utc_now()

    prescription.status = "issued"
    prescription.issued_at = now
    prescription.updated_at = now

    db.flush()
    db.refresh(prescription)

    return (
        serialize_prescription(
            db,
            prescription=prescription,
            visit=visit,
            context=context,
        ),
        prescription.id,
    )


# ==========================================
# Cancel prescription
# ==========================================


def cancel_prescription(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    prescription_code: str,
    data: CancelPrescriptionRequest,
):

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Consultation is cancelled."
        )

    prescription = find_prescription(
        db,
        context=context,
        visit=visit,
        prescription_code=prescription_code,
    )

    if prescription.status == "cancelled":
        raise ClinicalVisitConflict(
            "Prescription is already cancelled."
        )

    current = serialize_prescription(
        db,
        prescription=prescription,
        visit=visit,
        context=context,
    )

    validate_revision(
        current,
        data.expected_revision,
    )

    now = utc_now()

    prescription.status = "cancelled"
    prescription.cancelled_at = now

    prescription.cancellation_reason = (
        data.cancellation_reason
    )

    prescription.updated_at = now

    db.flush()
    db.refresh(prescription)

    return (
        serialize_prescription(
            db,
            prescription=prescription,
            visit=visit,
            context=context,
        ),
        prescription.id,
    )
