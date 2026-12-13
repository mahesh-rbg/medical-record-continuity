
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Doctor,
    Hospital,
    HospitalVisit,
    MedicalRecord,
    Prescription,
    PrescriptionItem,
    LabReport,
)

from app.schemas.patient import (
    HospitalVisitResponse,
    MedicalRecordResponse,
    PrescriptionResponse,
    PrescriptionItemResponse,
    PrescriptionDetailResponse,
    LabReportResponse,
)


# -----------------------------------------
# Hospital visits
# -----------------------------------------

def build_visit_query(patient_id: int):
    return (
        select(
            HospitalVisit,
            Doctor.full_name,
            Hospital.name,
        )
        .join(
            Doctor,
            HospitalVisit.doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
    )


def serialize_visit(row) -> HospitalVisitResponse:
    visit, doctor_name, hospital_name = row

    return HospitalVisitResponse(
        visit_code=visit.visit_code,
        visit_date=visit.visit_date,
        visit_type=visit.visit_type,
        chief_complaint=visit.chief_complaint,
        status=visit.status,
        doctor_name=doctor_name,
        hospital_name=hospital_name,
        completed_at=visit.completed_at,
    )


def get_patient_visits(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[HospitalVisitResponse]:

    statement = (
        build_visit_query(patient_id)
        .order_by(
            HospitalVisit.visit_date.desc(),
            HospitalVisit.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        serialize_visit(row)
        for row in rows
    ]


def get_patient_visit(
    db: Session,
    patient_id: int,
    visit_code: str,
) -> HospitalVisitResponse | None:

    statement = (
        build_visit_query(patient_id)
        .where(
            HospitalVisit.visit_code == visit_code
        )
    )

    row = db.execute(statement).one_or_none()

    if row is None:
        return None

    return serialize_visit(row)


# -----------------------------------------
# Medical records
# -----------------------------------------

def build_medical_record_query(patient_id: int):
    return (
        select(
            MedicalRecord,
            HospitalVisit.visit_code,
            HospitalVisit.visit_date,
            Doctor.full_name,
            Hospital.name,
        )
        .join(
            HospitalVisit,
            MedicalRecord.visit_id == HospitalVisit.id,
        )
        .join(
            Doctor,
            HospitalVisit.doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            MedicalRecord.is_archived.is_(False),
            MedicalRecord.status.in_(
                ["finalized", "amended"]
            ),
        )
    )


def serialize_medical_record(
    row,
) -> MedicalRecordResponse:

    (
        record,
        visit_code,
        visit_date,
        doctor_name,
        hospital_name,
    ) = row

    return MedicalRecordResponse(
        record_code=record.record_code,
        visit_code=visit_code,
        visit_date=visit_date,
        doctor_name=doctor_name,
        hospital_name=hospital_name,

        symptoms=record.symptoms,
        symptom_duration=record.symptom_duration,
        medical_history=record.medical_history,
        allergy_summary=record.allergy_summary,
        current_medications=record.current_medications,
        physical_examination=record.physical_examination,

        provisional_diagnosis=record.provisional_diagnosis,
        final_diagnosis=record.final_diagnosis,
        diagnosis_code=record.diagnosis_code,

        treatment_plan=record.treatment_plan,
        clinical_notes=record.clinical_notes,
        patient_instructions=record.patient_instructions,

        status=record.status,
        version_number=record.version_number,
        finalized_at=record.finalized_at,
    )


def get_patient_medical_records(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[MedicalRecordResponse]:

    statement = (
        build_medical_record_query(patient_id)
        .order_by(
            HospitalVisit.visit_date.desc(),
            MedicalRecord.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        serialize_medical_record(row)
        for row in rows
    ]


def get_patient_medical_record(
    db: Session,
    patient_id: int,
    record_code: str,
) -> MedicalRecordResponse | None:

    statement = (
        build_medical_record_query(patient_id)
        .where(
            MedicalRecord.record_code == record_code
        )
    )

    row = db.execute(statement).one_or_none()

    if row is None:
        return None

    return serialize_medical_record(row)


# -----------------------------------------
# Prescriptions
# -----------------------------------------

def build_prescription_query(patient_id: int):
    return (
        select(
            Prescription,
            HospitalVisit.visit_code,
            Doctor.full_name,
            Hospital.name,
        )
        .join(
            HospitalVisit,
            Prescription.visit_id == HospitalVisit.id,
        )
        .join(
            Doctor,
            Prescription.prescribed_by_doctor_id
            == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            Prescription.status == "issued",
        )
    )


def serialize_prescription(
    row,
) -> PrescriptionResponse:

    (
        prescription,
        visit_code,
        doctor_name,
        hospital_name,
    ) = row

    return PrescriptionResponse(
        prescription_code=prescription.prescription_code,
        visit_code=visit_code,
        prescription_date=prescription.prescription_date,
        doctor_name=doctor_name,
        hospital_name=hospital_name,
        general_instructions=(
            prescription.general_instructions
        ),
        status=prescription.status,
        issued_at=prescription.issued_at,
    )


def get_patient_prescriptions(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[PrescriptionResponse]:

    statement = (
        build_prescription_query(patient_id)
        .order_by(
            Prescription.prescription_date.desc(),
            Prescription.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        serialize_prescription(row)
        for row in rows
    ]


def get_patient_prescription(
    db: Session,
    patient_id: int,
    prescription_code: str,
) -> PrescriptionDetailResponse | None:

    statement = (
        build_prescription_query(patient_id)
        .where(
            Prescription.prescription_code
            == prescription_code
        )
    )

    row = db.execute(statement).one_or_none()

    if row is None:
        return None

    prescription = row[0]

    summary = serialize_prescription(row)

    item_statement = (
        select(PrescriptionItem)
        .where(
            PrescriptionItem.prescription_id
            == prescription.id
        )
        .order_by(
            PrescriptionItem.line_number.asc(),
            PrescriptionItem.id.asc(),
        )
    )

    items = db.scalars(item_statement).all()

    return PrescriptionDetailResponse(
        **summary.model_dump(),
        items=[
            PrescriptionItemResponse.model_validate(item)
            for item in items
        ],
    )


# -----------------------------------------
# Laboratory reports
# -----------------------------------------

def build_lab_report_query(patient_id: int):
    return (
        select(
            LabReport,
            HospitalVisit.visit_code,
            Doctor.full_name,
            Hospital.name,
        )
        .join(
            HospitalVisit,
            LabReport.visit_id == HospitalVisit.id,
        )
        .join(
            Doctor,
            LabReport.ordered_by_doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            LabReport.status == "completed",
        )
    )


def serialize_lab_report(
    row,
) -> LabReportResponse:

    (
        report,
        visit_code,
        doctor_name,
        hospital_name,
    ) = row

    return LabReportResponse(
        report_code=report.report_code,
        visit_code=visit_code,
        doctor_name=doctor_name,
        hospital_name=hospital_name,

        test_name=report.test_name,
        test_category=report.test_category,
        laboratory_name=report.laboratory_name,
        specimen_type=report.specimen_type,
        clinical_reason=report.clinical_reason,

        priority=report.priority,
        status=report.status,

        ordered_at=report.ordered_at,
        sample_collected_at=report.sample_collected_at,
        reported_at=report.reported_at,

        result_value=report.result_value,
        result_unit=report.result_unit,
        reference_range=report.reference_range,
        result_flag=report.result_flag,

        findings=report.findings,
        interpretation=report.interpretation,
        notes=report.notes,
    )


def get_patient_lab_reports(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[LabReportResponse]:

    statement = (
        build_lab_report_query(patient_id)
        .order_by(
            LabReport.reported_at.desc(),
            LabReport.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        serialize_lab_report(row)
        for row in rows
    ]


def get_patient_lab_report(
    db: Session,
    patient_id: int,
    report_code: str,
) -> LabReportResponse | None:

    statement = (
        build_lab_report_query(patient_id)
        .where(
            LabReport.report_code == report_code
        )
    )

    row = db.execute(statement).one_or_none()

    if row is None:
        return None

    return serialize_lab_report(row)
