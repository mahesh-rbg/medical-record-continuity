
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.clinical import (
    ClinicalContext,
)

from app.models import (
    HospitalVisit,
    LabReport,
)

from app.schemas.clinical_lab import (
    CreateLabOrderRequest,
    UpdateLabOrderRequest,
    LabTransitionRequest,
    CompleteLabReportRequest,
    CancelLabOrderRequest,
    ClinicalLabReportResponse,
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


ORDER_FIELDS = (
    "test_name",
    "test_category",
    "laboratory_name",
    "specimen_type",
    "clinical_reason",
    "priority",
)

RESULT_FIELDS = (
    "result_value",
    "result_unit",
    "reference_range",
    "result_flag",
    "findings",
    "interpretation",
    "notes",
)

TIMESTAMP_FIELDS = (
    "ordered_at",
    "sample_collected_at",
    "reported_at",
    "cancelled_at",
    "created_at",
    "updated_at",
)


def get_available_visit(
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
            "Consultation is cancelled."
        )

    return visit


def find_lab_report(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit: HospitalVisit,
    report_code: str,
):

    statement = (
        select(LabReport)
        .where(
            LabReport.visit_id == visit.id,

            LabReport.report_code
            == report_code,

            LabReport.ordered_by_doctor_id
            == context.doctor.id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    report = db.scalar(statement)

    if report is None:
        raise ClinicalVisitNotFound(
            "Laboratory report not found."
        )

    return report


def calculate_lab_revision(
    report: LabReport,
):

    snapshot = {
        "report_code": report.report_code,
        "status": report.status,

        "reviewed_by_doctor_id": (
            report.reviewed_by_doctor_id
        ),

        "cancellation_reason": (
            report.cancellation_reason
        ),
    }

    for field in ORDER_FIELDS + RESULT_FIELDS:

        snapshot[field] = getattr(
            report,
            field,
        )

    for field in TIMESTAMP_FIELDS:

        snapshot[field] = serialize_timestamp(
            getattr(report, field)
        )

    return calculate_snapshot_checksum(
        snapshot
    )


def serialize_lab_report(
    report: LabReport,
    visit: HospitalVisit,
    context: ClinicalContext,
):

    fields = {
        field: getattr(report, field)

        for field in (
            ORDER_FIELDS
            + RESULT_FIELDS
            + TIMESTAMP_FIELDS
        )
    }

    reviewer_name = None

    if report.reviewed_by_doctor_id is not None:

        if (
            report.reviewed_by_doctor_id
            == context.doctor.id
        ):
            reviewer_name = (
                context.doctor.full_name
            )

        elif report.reviewed_by_doctor is not None:

            reviewer_name = (
                report.reviewed_by_doctor.full_name
            )

    return ClinicalLabReportResponse(
        report_code=report.report_code,
        visit_code=visit.visit_code,

        doctor_code=context.doctor.doctor_code,
        doctor_name=context.doctor.full_name,

        hospital_code=(
            context.hospital.hospital_code
        ),

        hospital_name=context.hospital.name,

        reviewed_by_doctor_name=reviewer_name,

        status=report.status,

        cancellation_reason=(
            report.cancellation_reason
        ),

        revision=calculate_lab_revision(
            report
        ),

        **fields,
    )


def require_revision(
    report: LabReport,
    expected_revision: str,
):

    if (
        calculate_lab_revision(report)
        != expected_revision
    ):
        raise ClinicalVisitConflict(
            "Laboratory report has changed. "
            "Refresh before continuing."
        )


def persist_report(
    db: DBSession,
    *,
    report: LabReport,
    visit: HospitalVisit,
    context: ClinicalContext,
):

    report.updated_at = utc_now()

    db.flush()
    db.refresh(report)

    return (
        serialize_lab_report(
            report,
            visit,
            context,
        ),
        report.id,
    )


# ==========================================
# Order investigation
# ==========================================


def create_lab_order(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: CreateLabOrderRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(db, visit)

    now = utc_now()

    report = LabReport(
        report_code=(
            "LAB"
            + uuid4().hex[:24].upper()
        ),

        visit_id=visit.id,

        ordered_by_doctor_id=(
            context.doctor.id
        ),

        reviewed_by_doctor_id=None,

        status="ordered",

        ordered_at=now,
        sample_collected_at=None,
        reported_at=None,

        cancelled_at=None,
        cancellation_reason=None,

        created_at=now,
        updated_at=now,

        **data.model_dump(),
    )

    db.add(report)
    db.flush()
    db.refresh(report)

    return (
        serialize_lab_report(
            report,
            visit,
            context,
        ),
        report.id,
    )


# ==========================================
# List investigations
# ==========================================


def list_lab_reports(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    offset: int = 0,
    limit: int = 20,
    status: str | None = None,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    statement = select(LabReport).where(
        LabReport.visit_id == visit.id,

        LabReport.ordered_by_doctor_id
        == context.doctor.id,
    )

    if status is not None:

        statement = statement.where(
            LabReport.status == status
        )

    statement = (
        statement
        .order_by(
            LabReport.ordered_at.desc(),
            LabReport.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    reports = list(
        db.scalars(statement).all()
    )

    return (
        [
            serialize_lab_report(
                report,
                visit,
                context,
            )

            for report in reports
        ],
        None,
    )


# ==========================================
# Retrieve report
# ==========================================


def get_lab_report(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    return (
        serialize_lab_report(
            report,
            visit,
            context,
        ),
        report.id,
    )


# ==========================================
# Edit unprocessed order
# ==========================================


def update_lab_order(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
    data: UpdateLabOrderRequest,
):

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(db, visit)

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    if report.status != "ordered":

        raise ClinicalVisitConflict(
            "Only unprocessed laboratory "
            "orders can be edited."
        )

    require_revision(
        report,
        data.expected_revision,
    )

    updates = data.model_dump(
        exclude={"expected_revision"},
    )

    changed = {
        field: value

        for field, value in updates.items()

        if getattr(report, field) != value
    }

    if not changed:

        raise ClinicalVisitConflict(
            "No laboratory order changes "
            "were supplied."
        )

    for field, value in changed.items():

        setattr(
            report,
            field,
            value,
        )

    return persist_report(
        db,
        report=report,
        visit=visit,
        context=context,
    )


# ==========================================
# Record sample collection
# ==========================================


def collect_lab_sample(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
    data: LabTransitionRequest,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    if report.status != "ordered":

        raise ClinicalVisitConflict(
            "Sample collection requires "
            "an ordered investigation."
        )

    require_revision(
        report,
        data.expected_revision,
    )

    report.status = "sample_collected"

    report.sample_collected_at = max(
        utc_now(),
        report.ordered_at,
    )

    return persist_report(
        db,
        report=report,
        visit=visit,
        context=context,
    )


# ==========================================
# Begin processing
# ==========================================


def process_lab_report(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
    data: LabTransitionRequest,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    if report.status not in {
        "ordered",
        "sample_collected",
    }:

        raise ClinicalVisitConflict(
            "Investigation cannot enter "
            "processing from its current state."
        )

    require_revision(
        report,
        data.expected_revision,
    )

    report.status = "processing"

    return persist_report(
        db,
        report=report,
        visit=visit,
        context=context,
    )


# ==========================================
# Complete and review report
# ==========================================


def complete_lab_report(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
    data: CompleteLabReportRequest,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    if report.status != "processing":

        raise ClinicalVisitConflict(
            "Only investigations in processing "
            "can be completed."
        )

    require_revision(
        report,
        data.expected_revision,
    )

    results = data.model_dump(
        exclude={"expected_revision"},
    )

    for field, value in results.items():

        setattr(
            report,
            field,
            value,
        )

    report.status = "completed"

    report.reported_at = max(
        utc_now(),
        report.ordered_at,

        report.sample_collected_at
        or report.ordered_at,
    )

    report.reviewed_by_doctor_id = (
        context.doctor.id
    )

    return persist_report(
        db,
        report=report,
        visit=visit,
        context=context,
    )


# ==========================================
# Cancel investigation
# ==========================================


def cancel_lab_order(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    report_code: str,
    data: CancelLabOrderRequest,
):

    visit = get_available_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    report = find_lab_report(
        db,
        context=context,
        visit=visit,
        report_code=report_code,
    )

    if report.status in {
        "completed",
        "cancelled",
    }:

        raise ClinicalVisitConflict(
            "Completed or cancelled laboratory "
            "reports cannot be cancelled."
        )

    require_revision(
        report,
        data.expected_revision,
    )

    report.status = "cancelled"

    report.cancelled_at = max(
        utc_now(),
        report.ordered_at,

        report.sample_collected_at
        or report.ordered_at,
    )

    report.cancellation_reason = (
        data.cancellation_reason
    )

    return persist_report(
        db,
        report=report,
        visit=visit,
        context=context,
    )
