
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)


ClinicalText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=10000,
    ),
]

ShortText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=150,
    ),
]

DiagnosisCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        max_length=30,
    ),
]

ChangeReason = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=500,
    ),
]


CLINICAL_RECORD_FIELDS = (
    "symptoms",
    "symptom_duration",
    "medical_history",
    "allergy_summary",
    "current_medications",
    "physical_examination",
    "provisional_diagnosis",
    "final_diagnosis",
    "diagnosis_code",
    "treatment_plan",
    "clinical_notes",
    "patient_instructions",
)


class ClinicalRecordFields(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    symptoms: ClinicalText | None = None
    symptom_duration: ShortText | None = None

    medical_history: ClinicalText | None = None
    allergy_summary: ClinicalText | None = None
    current_medications: ClinicalText | None = None

    physical_examination: ClinicalText | None = None

    provisional_diagnosis: ClinicalText | None = None
    final_diagnosis: ClinicalText | None = None
    diagnosis_code: DiagnosisCode | None = None

    treatment_plan: ClinicalText | None = None
    clinical_notes: ClinicalText | None = None
    patient_instructions: ClinicalText | None = None

    @field_validator(*CLINICAL_RECORD_FIELDS)
    @classmethod
    def normalize_empty_text(cls, value):

        if value == "":
            return None

        return value


class CreateMedicalRecordRequest(
    ClinicalRecordFields
):

    pass


class UpdateMedicalRecordRequest(
    ClinicalRecordFields
):

    expected_version: Annotated[
        int,
        Field(
            strict=True,
            ge=1,
            le=2147483647,
        ),
    ]

    change_reason: ChangeReason

    @model_validator(mode="after")
    def require_clinical_update(self):

        if not any(
            field in self.model_fields_set
            for field in CLINICAL_RECORD_FIELDS
        ):
            raise ValueError(
                "At least one clinical field "
                "must be supplied."
            )

        return self


class ClinicalMedicalRecordResponse(
    ClinicalRecordFields
):

    record_code: str
    visit_code: str

    doctor_code: str
    doctor_name: str

    hospital_code: str
    hospital_name: str

    status: Literal[
        "draft",
        "finalized",
        "amended",
    ]

    version_number: int

    finalized_at: datetime | None

    is_archived: bool
    archived_at: datetime | None

    created_at: datetime
    updated_at: datetime

    @field_serializer(
        "created_at",
        "updated_at",
        "finalized_at",
        "archived_at",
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
class FinalizeMedicalRecordRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    expected_version: Annotated[
        int,
        Field(strict=True, ge=1, le=2147483647),
    ]

    change_reason: ChangeReason


class AmendMedicalRecordRequest(
    UpdateMedicalRecordRequest
):
    pass


class RecordVersionResponse(BaseModel):

    record_code: str
    version_number: int
    changed_by_doctor_code: str
    changed_by_doctor_name: str

    change_type: Literal[
        "created",
        "updated",
        "finalized",
        "amended",
        "archived",
        "restored",
    ]

    change_reason: str
    snapshot_data: dict
    snapshot_checksum: str
    checksum_valid: bool
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime):

        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.astimezone(
            timezone.utc
        ).isoformat()