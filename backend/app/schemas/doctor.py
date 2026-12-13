
from datetime import datetime, timezone
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
)


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


UTCDateTime = Annotated[
    datetime,
    AfterValidator(normalize_utc),
]


class DoctorResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )


class DoctorProfileResponse(DoctorResponse):
    doctor_code: str
    full_name: str
    registration_number: str
    specialization: str
    qualification: str | None = None
    phone_number: str
    email: str | None = None
    is_verified: bool
    is_active: bool
    created_at: UTCDateTime
    updated_at: UTCDateTime


class DoctorHospitalResponse(DoctorResponse):
    hospital_id: int
    hospital_code: str
    hospital_name: str
    hospital_type: str | None = None
    department: str | None = None
    designation: str | None = None
    address: str
    city: str
    state: str
    postal_code: str | None = None
    phone_number: str | None = None
    email: str | None = None


class DoctorDashboardCounts(DoctorResponse):
    todays_visits: int = Field(ge=0)
    total_visits: int = Field(ge=0)
    in_progress_visits: int = Field(ge=0)
    completed_visits: int = Field(ge=0)
    upcoming_appointments: int = Field(ge=0)
    active_referrals: int = Field(ge=0)
    pending_follow_ups: int = Field(ge=0)
    overdue_follow_ups: int = Field(ge=0)
    active_patient_access_grants: int = Field(ge=0)


class DoctorDashboardResponse(DoctorResponse):
    doctor_code: str
    doctor_name: str
    specialization: str
    hospital: DoctorHospitalResponse
    counts: DoctorDashboardCounts
    generated_at: UTCDateTime


class DoctorAccessSummaryResponse(DoctorResponse):
    grant_id: int
    patient_code: str
    patient_name: str
    hospital_id: int
    verification_method: str
    access_reason: str
    granted_at: UTCDateTime
    expires_at: UTCDateTime
    remaining_seconds: int = Field(ge=0)
