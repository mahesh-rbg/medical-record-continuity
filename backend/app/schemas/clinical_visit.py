
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_serializer,
)


VisitType = Literal[
    "outpatient",
    "inpatient",
    "emergency",
    "follow_up",
]

VisitStatus = Literal[
    "in_progress",
    "completed",
    "cancelled",
]

ChiefComplaint = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=2000,
    ),
]

CancellationReason = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=5,
        max_length=1000,
    ),
]


class ClinicalRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )


class CreateVisitRequest(ClinicalRequest):
    visit_type: VisitType = "outpatient"
    chief_complaint: ChiefComplaint


class UpdateVisitRequest(ClinicalRequest):
    visit_type: VisitType
    chief_complaint: ChiefComplaint


class CancelVisitRequest(ClinicalRequest):
    cancellation_reason: CancellationReason


class ClinicalVisitResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    visit_code: str

    patient_code: str
    patient_name: str

    doctor_code: str
    doctor_name: str

    hospital_id: int
    hospital_name: str

    visit_date: datetime
    visit_type: VisitType
    chief_complaint: str

    status: VisitStatus

    completed_at: datetime | None
    cancellation_reason: str | None

    created_at: datetime
    updated_at: datetime

    @field_serializer(
        "visit_date",
        "completed_at",
        "created_at",
        "updated_at",
    )
    def serialize_datetime(
        self,
        value: datetime | None,
    ):
        if value is None:
            return None

        if value.tzinfo is None:
            value = value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        ).isoformat()
