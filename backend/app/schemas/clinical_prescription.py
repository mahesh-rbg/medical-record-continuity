
from datetime import date, datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    model_validator,
)


Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]

Text100 = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

Text50 = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=50,
    ),
]

Text30 = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=30,
    ),
]

Instructions = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=5000,
    ),
]

PositiveInteger = Annotated[
    int,
    Field(
        strict=True,
        gt=0,
        le=2147483647,
    ),
]


class PrescriptionItemRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    medicine_name: Name

    generic_name: Name | None = None
    strength: Text100 | None = None
    dosage_form: Text50 | None = None

    dose: Text100
    frequency: Text100
    route: Text50

    duration_days: PositiveInteger | None = None

    quantity: PositiveInteger | None = None
    quantity_unit: Text30 | None = None

    start_date: date | None = None
    end_date: date | None = None

    instructions: Instructions | None = None

    @model_validator(mode="after")
    def validate_medication_details(self):

        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError(
                "End date cannot precede start date."
            )

        if (
            (self.quantity is None)
            != (self.quantity_unit is None)
        ):
            raise ValueError(
                "Quantity and quantity unit "
                "must be supplied together."
            )

        return self


MedicineList = Annotated[
    list[PrescriptionItemRequest],
    Field(
        min_length=1,
        max_length=50,
    ),
]


class CreatePrescriptionRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    general_instructions: Instructions | None = None

    items: MedicineList


class UpdatePrescriptionRequest(
    CreatePrescriptionRequest
):

    expected_revision: Annotated[
        str,
        StringConstraints(
            pattern=r"^[a-f0-9]{64}$",
        ),
    ]


class IssuePrescriptionRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    expected_revision: Annotated[
        str,
        StringConstraints(
            pattern=r"^[a-f0-9]{64}$",
        ),
    ]


class CancelPrescriptionRequest(
    IssuePrescriptionRequest
):

    cancellation_reason: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=5,
            max_length=500,
        ),
    ]


class ClinicalPrescriptionItemResponse(
    PrescriptionItemRequest
):

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )

    line_number: int


class ClinicalPrescriptionResponse(BaseModel):

    prescription_code: str
    visit_code: str

    doctor_code: str
    doctor_name: str

    hospital_code: str
    hospital_name: str

    prescription_date: datetime

    general_instructions: str | None

    status: Literal[
        "draft",
        "issued",
        "cancelled",
    ]

    issued_at: datetime | None
    cancelled_at: datetime | None

    cancellation_reason: str | None

    created_at: datetime
    updated_at: datetime

    revision: str

    items: list[
        ClinicalPrescriptionItemResponse
    ]

    @field_serializer(
        "prescription_date",
        "issued_at",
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
