
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.doctor import UTCDateTime

from app.schemas.patient import (
    PatientProfileResponse,
    PatientDashboardCounts,
    RecentVisitResponse,
)


# ==================================================
# 1. BASE RESPONSE
# ==================================================


class WorkspaceResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )


# ==================================================
# 2. ACCESS GRANT CONTEXT
# ==================================================


class WorkspaceAccessResponse(WorkspaceResponse):

    grant_id: int

    doctor_code: str

    doctor_name: str

    hospital_id: int

    hospital_code: str

    hospital_name: str

    verification_method: Literal["dob", "otp"]

    access_reason: str

    granted_at: UTCDateTime

    expires_at: UTCDateTime

    remaining_seconds: int = Field(ge=0)

    access_mode: Literal["read_only"] = "read_only"


# ==================================================
# 3. PATIENT WORKSPACE OVERVIEW
# ==================================================


class PatientWorkspaceResponse(WorkspaceResponse):

    access: WorkspaceAccessResponse

    patient: PatientProfileResponse

    counts: PatientDashboardCounts

    recent_visits: list[RecentVisitResponse]

    hospitals_visited: int = Field(ge=0)

    data_status: Literal["empty", "available"]

    generated_at: UTCDateTime


# ==================================================
# 4. MEDICAL TIMELINE EVENT
# ==================================================


class MedicalTimelineEventResponse(WorkspaceResponse):

    event_type: Literal[
        "hospital_visit",
        "medical_record",
        "prescription",
        "lab_report",
        "appointment",
        "referral",
        "follow_up",
        "vital_sign",
        "allergy",
    ]

    event_code: str | None = None

    visit_code: str | None = None

    title: str

    description: str | None = None

    doctor_name: str | None = None

    hospital_name: str | None = None

    status: str | None = None

    occurred_at: UTCDateTime


# ==================================================
# 5. MEDICAL TIMELINE RESPONSE
# ==================================================


class MedicalTimelineResponse(WorkspaceResponse):

    patient_code: str

    events: list[MedicalTimelineEventResponse]

    offset: int = Field(ge=0)

    limit: int = Field(ge=1, le=100)

    returned_count: int = Field(ge=0)

    has_more: bool

    generated_at: UTCDateTime
