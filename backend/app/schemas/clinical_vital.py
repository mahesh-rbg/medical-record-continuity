
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    model_validator,
)


MEASUREMENT_FIELDS = (
    "height_cm",
    "weight_kg",
    "temperature_c",
    "systolic_bp",
    "diastolic_bp",
    "pulse_rate",
    "spo2_percent",
    "respiratory_rate",
    "blood_glucose_mg_dl",
    "pain_score",
)


class CreateVitalSignRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
    )

    height_cm: Annotated[
        Decimal,
        Field(
            ge=1,
            le=300,
            max_digits=5,
            decimal_places=2,
        ),
    ] | None = None

    weight_kg: Annotated[
        Decimal,
        Field(
            ge=0.01,
            le=1000,
            max_digits=6,
            decimal_places=2,
        ),
    ] | None = None

    temperature_c: Annotated[
        Decimal,
        Field(
            ge=10,
            le=60,
            max_digits=4,
            decimal_places=2,
        ),
    ] | None = None

    systolic_bp: Annotated[
        int,
        Field(
            strict=True,
            gt=0,
            le=400,
        ),
    ] | None = None

    diastolic_bp: Annotated[
        int,
        Field(
            strict=True,
            ge=0,
            le=300,
        ),
    ] | None = None

    pulse_rate: Annotated[
        int,
        Field(
            strict=True,
            ge=0,
            le=400,
        ),
    ] | None = None

    spo2_percent: Annotated[
        Decimal,
        Field(
            ge=0,
            le=100,
            max_digits=5,
            decimal_places=2,
        ),
    ] | None = None

    respiratory_rate: Annotated[
        int,
        Field(
            strict=True,
            ge=0,
            le=200,
        ),
    ] | None = None

    blood_glucose_mg_dl: Annotated[
        Decimal,
        Field(
            ge=0,
            le=3000,
            max_digits=6,
            decimal_places=2,
        ),
    ] | None = None

    pain_score: Annotated[
        int,
        Field(
            strict=True,
            ge=0,
            le=10,
        ),
    ] | None = None

    notes: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            max_length=2000,
        ),
    ] | None = None

    @model_validator(mode="after")
    def validate_measurements(self):

        if not any(
            getattr(self, field) is not None
            for field in MEASUREMENT_FIELDS
        ):
            raise ValueError(
                "At least one measurement is required."
            )

        if (
            self.systolic_bp is not None
            and self.diastolic_bp is not None
            and self.diastolic_bp > self.systolic_bp
        ):
            raise ValueError(
                "Diastolic blood pressure cannot "
                "exceed systolic blood pressure."
            )

        if self.notes == "":
            self.notes = None

        return self


class ClinicalVitalSignResponse(BaseModel):

    vital_id: int
    visit_code: str

    measured_by_doctor_code: str
    measured_by_doctor_name: str

    measured_at: datetime

    height_cm: float | None
    weight_kg: float | None
    temperature_c: float | None

    systolic_bp: int | None
    diastolic_bp: int | None
    pulse_rate: int | None

    spo2_percent: float | None
    respiratory_rate: int | None

    blood_glucose_mg_dl: float | None
    pain_score: int | None

    bmi: float | None
    notes: str | None

    created_at: datetime

    @field_serializer(
        "measured_at",
        "created_at",
    )
    def serialize_datetime(
        self,
        value: datetime,
    ):

        if value.tzinfo is None:
            value = value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        ).isoformat()
