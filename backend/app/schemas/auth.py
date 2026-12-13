
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.config import settings
from app.core.security import is_valid_otp_format


# ==========================================
# Shared authentication data types
# ==========================================

DummyAadhaar = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[0-9]{12}$",
        min_length=12,
        max_length=12,
    ),
]

DoctorCode = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[A-Z0-9]+$",
        min_length=3,
        max_length=20,
    ),
]

ChallengeID = Annotated[
    str,
    StringConstraints(
        strict=True,
        pattern=r"^[a-f0-9]{32}$",
        min_length=32,
        max_length=32,
    ),
]

PositiveID = Annotated[
    int,
    Field(strict=True, gt=0),
]

AccessReason = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=5,
        max_length=500,
    ),
]

UserRole = Literal["patient", "doctor"]

VerificationMethod = Literal["dob", "otp"]


# ==========================================
# Base schema configuration
# ==========================================

class AuthRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )


class AuthResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
    )


# ==========================================
# Patient authentication requests
# ==========================================

class PatientDOBLoginRequest(AuthRequest):

    dummy_aadhaar: DummyAadhaar
    date_of_birth: date

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(
        cls,
        value: date,
    ) -> date:

        if value > date.today():
            raise ValueError(
                "Date of birth cannot be in the future."
            )

        return value


class PatientOTPRequest(AuthRequest):

    dummy_aadhaar: DummyAadhaar


# ==========================================
# Doctor authentication requests
# ==========================================


class DoctorOTPRequest(AuthRequest):

    doctor_code: DoctorCode

    @field_validator("doctor_code", mode="before")
    @classmethod
    def normalize_doctor_code(cls, value):

        if isinstance(value, str):
            return value.strip().upper()

        return value



# ==========================================
# OTP verification requests
# ==========================================

class OTPVerificationRequest(AuthRequest):

    challenge_id: ChallengeID
    otp: str = Field(
        strict=True,
        min_length=6,
        max_length=8,
    )

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, value: str) -> str:

        if not is_valid_otp_format(value):
            raise ValueError(
                f"OTP must contain exactly "
                f"{settings.OTP_LENGTH} ASCII digits."
            )

        return value


# ==========================================
# Patient access verification requests
# ==========================================

class PatientAccessDOBRequest(
    PatientDOBLoginRequest
):

    hospital_id: PositiveID
    access_reason: AccessReason


class PatientAccessOTPRequest(
    PatientOTPRequest
):

    hospital_id: PositiveID
    access_reason: AccessReason


class PatientAccessOTPVerifyRequest(
    OTPVerificationRequest
):

    hospital_id: PositiveID
    access_reason: AccessReason


# ==========================================
# OTP challenge response
# ==========================================

class OTPChallengeResponse(AuthResponse):

    challenge_id: ChallengeID
    expires_at: datetime

    expires_in_seconds: int = Field(gt=0)

    resend_after_seconds: int = Field(ge=0)

    message: str = (
        "If the account is eligible, "
        "an OTP will be issued."
    )


# ==========================================
# Patient identity response
# ==========================================

class PatientIdentityResponse(AuthResponse):

    patient_code: str
    full_name: str


# ==========================================
# Doctor identity response
# ==========================================

class DoctorIdentityResponse(AuthResponse):

    doctor_code: str
    full_name: str
    specialization: str
    is_verified: bool


# ==========================================
# Hospital affiliation response
# ==========================================

class HospitalAffiliationResponse(AuthResponse):

    hospital_id: PositiveID
    hospital_code: str
    hospital_name: str

    department: str | None = None
    designation: str | None = None


# ==========================================
# Authentication response
# ==========================================

class AuthenticationResponse(AuthResponse):

    authenticated: Literal[True] = True

    role: UserRole
    expires_at: datetime

    patient: PatientIdentityResponse | None = None

    doctor: DoctorIdentityResponse | None = None

    hospitals: list[
        HospitalAffiliationResponse
    ] = Field(default_factory=list)

    message: str = "Authentication successful."

    @model_validator(mode="after")
    def validate_role_identity(
        self,
    ) -> "AuthenticationResponse":

        if self.role == "patient":

            if (
                self.patient is None
                or self.doctor is not None
                or self.hospitals
            ):
                raise ValueError(
                    "Invalid patient authentication response."
                )

        if self.role == "doctor":

            if (
                self.doctor is None
                or self.patient is not None
            ):
                raise ValueError(
                    "Invalid doctor authentication response."
                )

        return self


# ==========================================
# Session status response
# ==========================================

class SessionStatusResponse(AuthResponse):

    authenticated: bool

    role: UserRole | None = None
    expires_at: datetime | None = None

    patient: PatientIdentityResponse | None = None
    doctor: DoctorIdentityResponse | None = None

    @model_validator(mode="after")
    def validate_session_status(
        self,
    ) -> "SessionStatusResponse":

        if not self.authenticated:

            if any(
                value is not None
                for value in (
                    self.role,
                    self.expires_at,
                    self.patient,
                    self.doctor,
                )
            ):
                raise ValueError(
                    "Unauthenticated sessions cannot "
                    "contain identity information."
                )

            return self

        if self.role is None or self.expires_at is None:
            raise ValueError(
                "Authenticated sessions require "
                "a role and expiration."
            )

        if self.role == "patient":

            if (
                self.patient is None
                or self.doctor is not None
            ):
                raise ValueError(
                    "Invalid patient session identity."
                )

        if self.role == "doctor":

            if (
                self.doctor is None
                or self.patient is not None
            ):
                raise ValueError(
                    "Invalid doctor session identity."
                )

        return self


# ==========================================
# Patient access grant response
# ==========================================

class PatientAccessGrantResponse(AuthResponse):

    grant_id: PositiveID

    patient: PatientIdentityResponse

    hospital_id: PositiveID

    verification_method: VerificationMethod

    access_reason: str

    expires_at: datetime

    message: str = "Patient access granted."


# ==========================================
# General response
# ==========================================

class MessageResponse(AuthResponse):

    message: str
