
from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import AfterValidator, Field

from app.schemas.patient import PatientResponse


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


UTCDateTime = Annotated[
    datetime,
    AfterValidator(normalize_utc),
]


class AppointmentResponse(PatientResponse):
    appointment_code: str
    appointment_type: str
    appointment_reason: str

    doctor_name: str
    hospital_name: str

    scheduled_start_at: UTCDateTime
    scheduled_end_at: UTCDateTime

    status: str

    confirmed_at: UTCDateTime | None = None
    checked_in_at: UTCDateTime | None = None
    completed_at: UTCDateTime | None = None
    cancelled_at: UTCDateTime | None = None

    cancellation_reason: str | None = None
    notes: str | None = None


class ReferralResponse(PatientResponse):
    referral_code: str
    source_visit_code: str

    referred_by_doctor_name: str
    source_hospital_name: str

    target_doctor_name: str | None = None
    target_hospital_name: str | None = None
    target_specialization: str

    referral_reason: str
    clinical_summary: str | None = None

    priority: str
    status: str

    referred_at: UTCDateTime
    recommended_by: UTCDateTime | None = None
    accepted_at: UTCDateTime | None = None
    completed_at: UTCDateTime | None = None

    outcome_summary: str | None = None
    closure_reason: str | None = None


class FollowUpResponse(PatientResponse):
    follow_up_code: str
    source_visit_code: str

    recommended_by_doctor_name: str
    source_hospital_name: str

    target_doctor_name: str | None = None
    target_hospital_name: str | None = None

    follow_up_type: str
    reason: str
    instructions: str | None = None

    priority: str
    status: str

    recommended_at: UTCDateTime
    due_at: UTCDateTime

    is_overdue: bool
    display_status: str

    completed_at: UTCDateTime | None = None
    outcome_summary: str | None = None

    cancelled_at: UTCDateTime | None = None
    cancellation_reason: str | None = None


class VitalSignResponse(PatientResponse):
    visit_code: str
    doctor_name: str
    hospital_name: str

    measured_at: UTCDateTime

    height_cm: float | None = None
    weight_kg: float | None = None
    temperature_c: float | None = None

    systolic_bp: int | None = None
    diastolic_bp: int | None = None

    pulse_rate: int | None = None
    spo2_percent: float | None = None
    respiratory_rate: int | None = None

    blood_glucose_mg_dl: float | None = None
    pain_score: int | None = None

    bmi: float | None = None

    notes: str | None = None


class HealthTrendPoint(PatientResponse):
    measured_at: UTCDateTime

    height_cm: float | None = None
    weight_kg: float | None = None
    temperature_c: float | None = None

    systolic_bp: int | None = None
    diastolic_bp: int | None = None

    pulse_rate: int | None = None
    spo2_percent: float | None = None
    respiratory_rate: int | None = None

    blood_glucose_mg_dl: float | None = None
    pain_score: int | None = None

    bmi: float | None = None


class HealthTrendsResponse(PatientResponse):
    measurement_count: int = Field(ge=0)

    points: list[HealthTrendPoint] = Field(
        default_factory=list
    )


class PatientAllergyResponse(PatientResponse):
    allergen: str
    allergy_type: str

    reaction: str | None = None
    severity: str

    onset_date: date | None = None
    status: str

    notes: str | None = None

    recorded_by_doctor_name: str
    recorded_at: UTCDateTime


class PatientAccessHistoryResponse(PatientResponse):
    doctor_name: str
    hospital_name: str | None = None

    action: str
    outcome: str

    verification_method: str | None = None

    occurred_at: UTCDateTime
