
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
)

from app.schemas.doctor import UTCDateTime


DummyAadhaar = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^0000[0-9]{8}$",
    ),
]

FullName = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=2,
        max_length=150,
    ),
]

PhoneNumber = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[0-9]{10}$",
    ),
]

EmailAddress = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        max_length=254,
        pattern=r"^[^@\s]+@example\.test$",
    ),
]

ShortText = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

AddressText = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=500,
    ),
]

PostalCode = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[0-9]{6}$",
    ),
]


class PatientRegistrationRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )

    dummy_aadhaar: DummyAadhaar
    full_name: FullName
    date_of_birth: date

    gender: Literal[
        "Male",
        "Female",
        "Other",
        "Prefer not to say",
    ] | None = None

    blood_group: Literal[
        "A+",
        "A-",
        "B+",
        "B-",
        "AB+",
        "AB-",
        "O+",
        "O-",
    ] | None = None

    phone_number: PhoneNumber | None = None
    email: EmailAddress | None = None
    address: AddressText | None = None
    city: ShortText | None = None
    state: ShortText | None = None
    postal_code: PostalCode | None = None

    emergency_contact_name: FullName | None = None
    emergency_contact_phone: PhoneNumber | None = None

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(
        cls,
        value: date,
    ) -> date:

        ist = timezone(
            timedelta(hours=5, minutes=30)
        )

        today = datetime.now(ist).date()

        if value > today:
            raise ValueError(
                "Date of birth cannot be in the future."
            )

        age = (
            today.year
            - value.year
            - (
                (today.month, today.day)
                < (value.month, value.day)
            )
        )

        if age > 130:
            raise ValueError(
                "Patient age cannot exceed 130 years."
            )

        return value


class PatientRegistrationResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )

    patient_code: str
    full_name: str
    masked_aadhaar: str
    hospital_id: int
    registered_at: UTCDateTime
    access_granted: Literal[False] = False
    message: str
