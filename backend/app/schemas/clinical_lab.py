
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)


def bounded_text(length: int):
    return Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            max_length=length,
        ),
    ]


TestName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=200,
    ),
]

Text50 = bounded_text(50)
Text100 = bounded_text(100)
Text150 = bounded_text(150)
Text200 = bounded_text(200)
Text255 = bounded_text(255)
ClinicalText = bounded_text(10000)

Revision = Annotated[
    str,
    StringConstraints(
        pattern=r"^[a-f0-9]{64}$",
    ),
]

LabPriority = Literal[
    "routine",
    "urgent",
    "stat",
]

LabStatus = Literal[
    "ordered",
    "sample_collected",
    "processing",
    "completed",
    "cancelled",
]

ResultFlag = Literal[
    "normal",
    "abnormal",
    "critical",
    "not_applicable",
]


class LabRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    @field_validator("*", mode="before")
    @classmethod
    def normalize_blank(cls, value):

        if isinstance(value, str):
            value = value.strip()

            if not value:
                return None

        return value


class CreateLabOrderRequest(LabRequest):

    test_name: TestName

    test_category: Text100 | None = None
    laboratory_name: Text200 | None = None
    specimen_type: Text100 | None = None

    clinical_reason: ClinicalText | None = None

    priority: LabPriority = "routine"


class UpdateLabOrderRequest(
    CreateLabOrderRequest
):

    expected_revision: Revision


class LabTransitionRequest(LabRequest):

    expected_revision: Revision


class CompleteLabReportRequest(
    LabTransitionRequest
):

    result_value: Text255 | None = None
    result_unit: Text50 | None = None

    reference_range: Text150 | None = None

    result_flag: ResultFlag | None = None

    findings: ClinicalText | None = None
    interpretation: ClinicalText | None = None
    notes: ClinicalText | None = None

    @model_validator(mode="after")
    def validate_result(self):

        if (
            self.result_value is None
            and self.findings is None
        ):
            raise ValueError(
                "A result value or clinical "
                "findings must be supplied."
            )

        if (
            self.result_unit is not None
            and self.result_value is None
        ):
            raise ValueError(
                "A result unit requires "
                "a result value."
            )

        return self


class CancelLabOrderRequest(
    LabTransitionRequest
):

    cancellation_reason: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=5,
            max_length=500,
        ),
    ]


class ClinicalLabReportResponse(BaseModel):

    report_code: str
    visit_code: str

    doctor_code: str
    doctor_name: str

    hospital_code: str
    hospital_name: str

    reviewed_by_doctor_name: str | None

    test_name: str
    test_category: str | None
    laboratory_name: str | None
    specimen_type: str | None

    clinical_reason: str | None

    priority: LabPriority
    status: LabStatus

    ordered_at: datetime
    sample_collected_at: datetime | None
    reported_at: datetime | None

    result_value: str | None
    result_unit: str | None
    reference_range: str | None
    result_flag: ResultFlag | None

    findings: str | None
    interpretation: str | None
    notes: str | None

    cancelled_at: datetime | None
    cancellation_reason: str | None

    created_at: datetime
    updated_at: datetime

    revision: str

    @field_serializer(
        "ordered_at",
        "sample_collected_at",
        "reported_at",
        "cancelled_at",
        "created_at",
        "updated_at",
    )
    def serialize_datetime(self, value):

        if value is None:
            return None

        if value.tzinfo is None:
            value = value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        ).isoformat()
