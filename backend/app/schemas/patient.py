
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PatientResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )


class PatientProfileResponse(PatientResponse):
    patient_code: str
    full_name: str
    date_of_birth: date
    age: int = Field(ge=0)
    gender: str | None = None
    blood_group: str | None = None

    phone_number: str | None = None
    email: str | None = None

    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None

    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None

    masked_aadhaar: str

    created_at: datetime
    updated_at: datetime


class PatientDashboardCounts(PatientResponse):
    hospital_visits: int = Field(ge=0)
    medical_records: int = Field(ge=0)
    prescriptions: int = Field(ge=0)
    lab_reports: int = Field(ge=0)
    upcoming_appointments: int = Field(ge=0)
    active_referrals: int = Field(ge=0)
    pending_follow_ups: int = Field(ge=0)
    overdue_follow_ups: int = Field(ge=0)


class RecentVisitResponse(PatientResponse):
    visit_code: str
    visit_date: datetime
    visit_type: str
    chief_complaint: str
    status: str
    doctor_name: str
    hospital_name: str


class PatientDashboardResponse(PatientResponse):
    patient_code: str
    full_name: str

    counts: PatientDashboardCounts

    recent_visits: list[RecentVisitResponse] = Field(
        default_factory=list
    )

    data_status: Literal[
        "empty",
        "available",
    ]

    generated_at: datetime


class HospitalVisitResponse(RecentVisitResponse):
    completed_at: datetime | None = None


class MedicalRecordResponse(PatientResponse):
    record_code: str
    visit_code: str
    visit_date: datetime

    doctor_name: str
    hospital_name: str

    symptoms: str | None = None
    symptom_duration: str | None = None
    medical_history: str | None = None
    allergy_summary: str | None = None
    current_medications: str | None = None
    physical_examination: str | None = None

    provisional_diagnosis: str | None = None
    final_diagnosis: str | None = None
    diagnosis_code: str | None = None

    treatment_plan: str | None = None
    clinical_notes: str | None = None
    patient_instructions: str | None = None

    status: str
    version_number: int
    finalized_at: datetime | None = None


class PrescriptionResponse(PatientResponse):
    prescription_code: str
    visit_code: str
    prescription_date: datetime

    doctor_name: str
    hospital_name: str

    general_instructions: str | None = None

    status: str
    issued_at: datetime | None = None


class LabReportResponse(PatientResponse):
    report_code: str
    visit_code: str

    doctor_name: str
    hospital_name: str

    test_name: str
    test_category: str | None = None
    laboratory_name: str | None = None
    specimen_type: str | None = None
    clinical_reason: str | None = None

    priority: str
    status: str

    ordered_at: datetime
    sample_collected_at: datetime | None = None
    reported_at: datetime | None = None

    result_value: str | None = None
    result_unit: str | None = None
    reference_range: str | None = None
    result_flag: str | None = None

    findings: str | None = None
    interpretation: str | None = None
    notes: str | None = None


class PrescriptionItemResponse(PatientResponse):
    line_number: int

    medicine_name: str
    generic_name: str | None = None
    strength: str | None = None
    dosage_form: str | None = None

    dose: str
    frequency: str
    route: str

    duration_days: int | None = None
    quantity: int | None = None
    quantity_unit: str | None = None

    start_date: date | None = None
    end_date: date | None = None

    instructions: str | None = None


class PrescriptionDetailResponse(PrescriptionResponse):
    items: list[PrescriptionItemResponse] = Field(
        default_factory=list
    )


class MedicalDocumentResponse(PatientResponse):
    document_code: str
    document_type: str
    title: str

    description: str | None = None

    original_filename: str
    mime_type: str
    file_size_bytes: int
    uploaded_at: datetime
