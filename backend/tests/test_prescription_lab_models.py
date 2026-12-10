from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models.prescription import Prescription
from app.models.prescription_item import PrescriptionItem
from app.models.lab_report import LabReport

from tests.test_authentication_models import (
    utc_now,
    save,
    assert_rejected,
)

from tests.test_clinical_models import (
    clinical_context,
    clinical_visit,
)


# ==================================================
# TEST DATA HELPERS
# ==================================================


def build_prescription(visit, number=1, **overrides):
    values = {
        "prescription_code": f"TESTPRE{number:06d}",
        "visit_id": visit.id,
        "prescribed_by_doctor_id": visit.doctor_id,
        "prescription_date": utc_now(),
        "general_instructions": "Fictional instructions",
        "status": "draft",
    }

    values.update(overrides)

    return Prescription(**values)


def build_prescription_item(
    prescription,
    line_number=1,
    **overrides,
):
    today = utc_now().date()

    values = {
        "prescription_id": prescription.id,
        "line_number": line_number,
        "medicine_name": f"Test Medicine {line_number}",
        "generic_name": "Fictional generic name",
        "strength": "Test strength",
        "dosage_form": "tablet",
        "dose": "Test dose",
        "frequency": "Test frequency",
        "route": "oral",
        "duration_days": 5,
        "quantity": 10,
        "quantity_unit": "tablets",
        "start_date": today,
        "end_date": today + timedelta(days=4),
        "instructions": "Fictional medicine instructions",
    }

    values.update(overrides)

    return PrescriptionItem(**values)


def build_lab_report(visit, number=1, **overrides):
    values = {
        "report_code": f"TESTLAB{number:06d}",
        "visit_id": visit.id,
        "ordered_by_doctor_id": visit.doctor_id,
        "test_name": "Complete Blood Count",
        "test_category": "Hematology",
        "laboratory_name": "Fictional Test Laboratory",
        "specimen_type": "Blood",
        "clinical_reason": "Fictional diagnostic reason",
        "priority": "routine",
        "status": "ordered",
        "ordered_at": utc_now(),
    }

    values.update(overrides)

    return LabReport(**values)


@pytest.fixture
def test_prescription_record(
    db_session,
    clinical_visit,
):
    return save(
        db_session,
        build_prescription(clinical_visit),
    )


@pytest.fixture
def lab_report_record(
    db_session,
    clinical_visit,
):
    return save(
        db_session,
        build_lab_report(clinical_visit),
    )


# ==================================================
# PRESCRIPTION TESTS — 9 TESTS
# ==================================================


def test_create_prescription(
    db_session,
    clinical_visit,
):
    prescription = save(
        db_session,
        build_prescription(clinical_visit),
    )

    db_session.refresh(prescription)

    assert prescription.id is not None
    assert prescription.prescription_code == "TESTPRE000001"
    assert prescription.visit_id == clinical_visit.id

    assert (
        prescription.prescribed_by_doctor_id
        == clinical_visit.doctor_id
    )

    assert prescription.status == "draft"
    assert prescription.issued_at is None


def test_retrieve_prescription(
    db_session,
    test_prescription_record,
):
    result = db_session.execute(
        select(Prescription).where(
            Prescription.prescription_code
            == test_prescription_record.prescription_code
        )
    ).scalar_one()

    assert result.id == test_prescription_record.id


def test_multiple_prescriptions_per_visit(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_prescription(clinical_visit, number=1),
    )

    save(
        db_session,
        build_prescription(clinical_visit, number=2),
    )

    prescriptions = db_session.execute(
        select(Prescription).where(
            Prescription.visit_id == clinical_visit.id
        )
    ).scalars().all()

    assert len(prescriptions) == 2


def test_duplicate_prescription_code(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_prescription(clinical_visit),
    )

    duplicate = build_prescription(clinical_visit)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_prescriptions_prescription_code",
    )


def test_issue_prescription(
    db_session,
    test_prescription_record,
):
    prescription = test_prescription_record

    save(
        db_session,
        build_prescription_item(prescription),
    )

    prescription.status = "issued"
    prescription.issued_at = utc_now()

    db_session.flush()
    db_session.refresh(prescription)

    assert prescription.status == "issued"
    assert prescription.issued_at is not None


def test_cancel_prescription(
    db_session,
    test_prescription_record,
):
    prescription = test_prescription_record

    prescription.status = "cancelled"
    prescription.cancelled_at = utc_now()
    prescription.cancellation_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(prescription)

    assert prescription.status == "cancelled"
    assert prescription.cancelled_at is not None
    assert prescription.cancellation_reason is not None


def test_issued_prescription_without_timestamp(
    db_session,
    clinical_visit,
):
    prescription = build_prescription(
        clinical_visit,
        status="issued",
        issued_at=None,
    )

    assert_rejected(
        db_session,
        prescription,
        3819,
        "ck_prescriptions_valid_issue_state",
    )


def test_cancelled_prescription_without_reason(
    db_session,
    clinical_visit,
):
    prescription = build_prescription(
        clinical_visit,
        status="cancelled",
        cancelled_at=utc_now(),
        cancellation_reason=None,
    )

    assert_rejected(
        db_session,
        prescription,
        3819,
        "ck_prescriptions_valid_cancellation_state",
    )


def test_invalid_prescription_visit(
    db_session,
    clinical_visit,
):
    prescription = build_prescription(
        clinical_visit,
        visit_id=-1,
    )

    assert_rejected(
        db_session,
        prescription,
        1452,
        "fk_prescriptions_visit_id_hospital_visits",
    )


# ==================================================
# PRESCRIPTION ITEM TESTS — 10 TESTS
# ==================================================


def test_create_prescription_item(
    db_session,
    test_prescription_record,
):
    item = save(
        db_session,
        build_prescription_item(
            test_prescription_record,
        ),
    )

    db_session.refresh(item)

    assert item.id is not None
    assert item.prescription_id == test_prescription_record.id
    assert item.medicine_name == "Test Medicine 1"
    assert item.line_number == 1
    assert item.duration_days == 5
    assert item.quantity == 10


def test_multiple_prescription_items(
    db_session,
    test_prescription_record,
):
    prescription = test_prescription_record

    save(
        db_session,
        build_prescription_item(
            prescription,
            line_number=1,
        ),
    )

    save(
        db_session,
        build_prescription_item(
            prescription,
            line_number=2,
        ),
    )

    items = db_session.execute(
        select(PrescriptionItem)
        .where(
            PrescriptionItem.prescription_id
            == prescription.id
        )
        .order_by(PrescriptionItem.line_number)
    ).scalars().all()

    assert len(items) == 2
    assert items[0].line_number == 1
    assert items[1].line_number == 2


def test_prescription_item_relationship(
    db_session,
    test_prescription_record,
):
    prescription = test_prescription_record

    item = build_prescription_item(prescription)

    prescription.items.append(item)

    db_session.flush()
    db_session.refresh(prescription)

    assert len(prescription.items) == 1
    assert prescription.items[0].id == item.id
    assert item.prescription.id == prescription.id


def test_update_prescription_item(
    db_session,
    test_prescription_record,
):
    item = save(
        db_session,
        build_prescription_item(
            test_prescription_record,
        ),
    )

    item.duration_days = 7
    item.quantity = 14

    item.end_date = (
        item.start_date + timedelta(days=6)
    )

    db_session.flush()
    db_session.refresh(item)

    assert item.duration_days == 7
    assert item.quantity == 14


def test_duplicate_prescription_line(
    db_session,
    test_prescription_record,
):
    save(
        db_session,
        build_prescription_item(
            test_prescription_record,
            line_number=1,
        ),
    )

    duplicate = build_prescription_item(
        test_prescription_record,
        line_number=1,
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_prescription_items_prescription_line",
    )


@pytest.mark.parametrize(
    "field,value,constraint",
    [
        (
            "line_number",
            0,
            "ck_prescription_items_valid_line_number",
        ),
        (
            "duration_days",
            0,
            "ck_prescription_items_valid_duration",
        ),
        (
            "quantity",
            -1,
            "ck_prescription_items_valid_quantity",
        ),
    ],
)
def test_invalid_prescription_item_value(
    db_session,
    test_prescription_record,
    field,
    value,
    constraint,
):
    item = build_prescription_item(
        test_prescription_record,
        **{field: value},
    )

    assert_rejected(
        db_session,
        item,
        3819,
        constraint,
    )


def test_invalid_prescription_medication_dates(
    db_session,
    test_prescription_record,
):
    today = utc_now().date()

    item = build_prescription_item(
        test_prescription_record,
        start_date=today,
        end_date=today - timedelta(days=1),
    )

    assert_rejected(
        db_session,
        item,
        3819,
        "ck_prescription_items_valid_medication_dates",
    )


def test_invalid_prescription_item_foreign_key(
    db_session,
    test_prescription_record,
):
    item = build_prescription_item(
        test_prescription_record,
        prescription_id=-1,
    )

    assert_rejected(
        db_session,
        item,
        1452,
        "fk_prescription_items_prescription_id_prescriptions",
    )


# ==================================================
# LAB REPORT TESTS — 11 TESTS
# ==================================================


def test_create_lab_report(
    db_session,
    clinical_visit,
):
    report = save(
        db_session,
        build_lab_report(clinical_visit),
    )

    db_session.refresh(report)

    assert report.id is not None
    assert report.report_code == "TESTLAB000001"
    assert report.visit_id == clinical_visit.id
    assert report.status == "ordered"
    assert report.priority == "routine"

    assert (
        report.ordered_by_doctor_id
        == clinical_visit.doctor_id
    )


def test_retrieve_lab_report(
    db_session,
    lab_report_record,
):
    result = db_session.execute(
        select(LabReport).where(
            LabReport.report_code
            == lab_report_record.report_code
        )
    ).scalar_one()

    assert result.id == lab_report_record.id
    assert result.test_name == "Complete Blood Count"


def test_multiple_lab_reports_per_visit(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_lab_report(
            clinical_visit,
            number=1,
        ),
    )

    save(
        db_session,
        build_lab_report(
            clinical_visit,
            number=2,
            test_name="Fictional Glucose Test",
        ),
    )

    reports = db_session.execute(
        select(LabReport).where(
            LabReport.visit_id == clinical_visit.id
        )
    ).scalars().all()

    assert len(reports) == 2


def test_duplicate_lab_report_code(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_lab_report(clinical_visit),
    )

    duplicate = build_lab_report(clinical_visit)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_lab_reports_report_code",
    )


def test_collect_lab_sample(
    db_session,
    lab_report_record,
):
    report = lab_report_record

    report.status = "sample_collected"

    report.sample_collected_at = (
        report.ordered_at + timedelta(minutes=10)
    )

    db_session.flush()
    db_session.refresh(report)

    assert report.status == "sample_collected"
    assert report.sample_collected_at is not None


def test_process_lab_report(
    db_session,
    lab_report_record,
):
    report = lab_report_record

    report.sample_collected_at = (
        report.ordered_at + timedelta(minutes=10)
    )

    report.status = "processing"

    db_session.flush()
    db_session.refresh(report)

    assert report.status == "processing"


def test_complete_lab_report(
    db_session,
    lab_report_record,
):
    report = lab_report_record

    report.sample_collected_at = (
        report.ordered_at + timedelta(minutes=10)
    )

    report.reported_at = (
        report.ordered_at + timedelta(hours=1)
    )

    report.reviewed_by_doctor_id = (
        report.ordered_by_doctor_id
    )

    report.status = "completed"
    report.result_value = "Fictional result"
    report.result_flag = "normal"
    report.findings = "Fictional laboratory findings"
    report.interpretation = "Test interpretation"

    db_session.flush()
    db_session.refresh(report)

    assert report.status == "completed"
    assert report.reported_at is not None
    assert report.reviewed_by_doctor_id is not None
    assert report.result_flag == "normal"


def test_cancel_lab_report(
    db_session,
    lab_report_record,
):
    report = lab_report_record

    report.status = "cancelled"
    report.cancelled_at = utc_now()
    report.cancellation_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(report)

    assert report.status == "cancelled"
    assert report.cancelled_at is not None
    assert report.cancellation_reason is not None


def test_completed_lab_report_without_timestamp(
    db_session,
    clinical_visit,
):
    report = build_lab_report(
        clinical_visit,
        status="completed",
        reported_at=None,
        reviewed_by_doctor_id=clinical_visit.doctor_id,
    )

    assert_rejected(
        db_session,
        report,
        3819,
        "ck_lab_reports_valid_completion_state",
    )


def test_completed_lab_report_without_reviewer(
    db_session,
    clinical_visit,
):
    report = build_lab_report(
        clinical_visit,
        status="completed",
        reported_at=utc_now() + timedelta(hours=1),
        reviewed_by_doctor_id=None,
    )

    assert_rejected(
        db_session,
        report,
        3819,
        "ck_lab_reports_valid_completion_state",
    )


def test_cancelled_lab_report_without_reason(
    db_session,
    clinical_visit,
):
    report = build_lab_report(
        clinical_visit,
        status="cancelled",
        cancelled_at=utc_now(),
        cancellation_reason=None,
    )

    assert_rejected(
        db_session,
        report,
        3819,
        "ck_lab_reports_valid_cancellation_state",
    )