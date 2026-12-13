
from enum import StrEnum
from ipaddress import ip_address
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.models.audit_log import AuditLog
from app.models.session import Session
from app.models.patient_access_grant import PatientAccessGrant


ActorType = Literal[
    "patient",
    "doctor",
    "system",
    "anonymous",
]

AuditOutcome = Literal[
    "success",
    "failure",
    "denied",
]


# ==========================================
# Audit service exceptions
# ==========================================

class AuditServiceError(ValueError):
    pass


# ==========================================
# Supported audit actions
# ==========================================



class AuditAction(StrEnum):

    PATIENT_LOGIN = "patient_login"
    DOCTOR_LOGIN = "doctor_login"

    OTP_REQUESTED = "otp_requested"
    OTP_VERIFIED = "otp_verified"

    SESSION_CREATED = "session_created"
    SESSION_REVOKED = "session_revoked"

    LOGOUT = "logout"

    PATIENT_ACCESS_REQUESTED = "patient_access_requested"
    PATIENT_ACCESS_GRANTED = "patient_access_granted"
    PATIENT_ACCESS_DENIED = "patient_access_denied"
    PATIENT_ACCESS_REVOKED = "patient_access_revoked"

    PATIENT_REGISTERED = "patient_registered"

    HOSPITAL_VISIT_CREATED = "hospital_visit_created"
    HOSPITAL_VISIT_VIEWED = "hospital_visit_viewed"
    HOSPITAL_VISIT_UPDATED = "hospital_visit_updated"
    HOSPITAL_VISIT_CANCELLED = "hospital_visit_cancelled"
    HOSPITAL_VISIT_COMPLETED = "hospital_visit_completed"

    VITAL_SIGN_CREATED = "vital_sign_created"
    VITAL_SIGN_VIEWED = "vital_sign_viewed"

    MEDICAL_RECORD_VIEWED = "medical_record_viewed"
    MEDICAL_RECORD_CREATED = "medical_record_created"
    MEDICAL_RECORD_UPDATED = "medical_record_updated"
    MEDICAL_RECORD_FINALIZED = "medical_record_finalized"
    MEDICAL_RECORD_AMENDED = "medical_record_amended"
    MEDICAL_RECORD_ARCHIVED = "medical_record_archived"

    AUTHORIZATION_DENIED = "authorization_denied"
    CSRF_VALIDATION_FAILED = "csrf_validation_failed"

    PRESCRIPTION_CREATED = "prescription_created"
    PRESCRIPTION_VIEWED = "prescription_viewed"
    PRESCRIPTION_UPDATED = "prescription_updated"
    PRESCRIPTION_ISSUED = "prescription_issued"
    PRESCRIPTION_CANCELLED = "prescription_cancelled"

    LAB_REPORT_ORDERED = "lab_report_ordered"
    LAB_REPORT_VIEWED = "lab_report_viewed"
    LAB_REPORT_UPDATED = "lab_report_updated"
    LAB_SAMPLE_COLLECTED = "lab_sample_collected"
    LAB_REPORT_PROCESSING = "lab_report_processing"
    LAB_REPORT_COMPLETED = "lab_report_completed"
    LAB_REPORT_CANCELLED = "lab_report_cancelled"

    CARE_TARGETS_VIEWED = "care_targets_viewed"
    REFERRAL_CREATED = "referral_created"
    REFERRAL_VIEWED = "referral_viewed"
    REFERRAL_ACCEPTED = "referral_accepted"
    REFERRAL_DECLINED = "referral_declined"
    REFERRAL_CANCELLED = "referral_cancelled"
    REFERRAL_COMPLETED = "referral_completed"
    FOLLOW_UP_CREATED = "follow_up_created"
    FOLLOW_UP_VIEWED = "follow_up_viewed"
    FOLLOW_UP_CANCELLED = "follow_up_cancelled"
    FOLLOW_UP_COMPLETED = "follow_up_completed"
    APPOINTMENT_CREATED = "appointment_created"
    APPOINTMENT_VIEWED = "appointment_viewed"
    APPOINTMENT_CONFIRMED = "appointment_confirmed"
    APPOINTMENT_CHECKED_IN = "appointment_checked_in"
    APPOINTMENT_COMPLETED = "appointment_completed"
    APPOINTMENT_CANCELLED = "appointment_cancelled"
    APPOINTMENT_NO_SHOW = "appointment_no_show"

# ==========================================
# Allowed resource types
# ==========================================

ALLOWED_RESOURCE_TYPES = frozenset({
    "patient",
    "doctor",
    "hospital",
    "session",
    "otp_verification",
    "patient_access_grant",
    "hospital_visit",
    "vital_sign",
    "medical_record",
    "prescription",
    "lab_report",
    "appointment",
    "referral",
    "follow_up",
    "medical_document",
    "patient_allergy",
    "record_version",
    "audit_log",
})


# ==========================================
# Safe metadata values
# ==========================================

ALLOWED_METADATA_VALUES = {
    "purpose": frozenset({
        "patient_login",
        "doctor_login",
        "patient_access",
    }),

    "verification_method": frozenset({
        "dob",
        "otp",
    }),

    "role": frozenset({
        "patient",
        "doctor",
    }),

    "reason_code": frozenset({
        "invalid_credentials",
        "invalid_challenge",
        "incorrect_otp",
        "expired",
        "already_consumed",
        "invalidated",
        "attempt_limit",
        "ineligible_identity",
        "invalid_purpose",
        "cooldown",
        "unauthorized",
        "invalid_session",
        "invalid_csrf",
        "inactive_account",
        "invalid_affiliation",
        "access_expired",
        "access_revoked",
        "user_logout",
        "delivery_failed",
    }),
}


# ==========================================
# Request ID generation
# ==========================================

def generate_request_id() -> str:

    return str(uuid4())


def validate_request_id(
    request_id: str | None,
) -> str:

    if request_id is None:
        return generate_request_id()

    try:

        return str(UUID(request_id))

    except (ValueError, TypeError, AttributeError):

        raise AuditServiceError(
            "Invalid request ID."
        ) from None


# ==========================================
# Actor validation
# ==========================================

def validate_actor(
    *,
    actor_type: ActorType,
    actor_patient_id: int | None,
    actor_doctor_id: int | None,
) -> None:

    if actor_type == "patient":

        if (
            actor_patient_id is None
            or actor_doctor_id is not None
        ):

            raise AuditServiceError(
                "Invalid patient audit actor."
            )

    elif actor_type == "doctor":

        if (
            actor_doctor_id is None
            or actor_patient_id is not None
        ):

            raise AuditServiceError(
                "Invalid doctor audit actor."
            )

    elif actor_type in ("system", "anonymous"):

        if (
            actor_patient_id is not None
            or actor_doctor_id is not None
        ):

            raise AuditServiceError(
                "Invalid system or anonymous actor."
            )

    else:

        raise AuditServiceError(
            "Invalid audit actor type."
        )


# ==========================================
# Metadata validation
# ==========================================

def validate_event_metadata(
    metadata: dict | None,
) -> dict | None:

    if metadata is None:
        return None

    if not isinstance(metadata, dict):

        raise AuditServiceError(
            "Audit metadata must be a dictionary."
        )

    safe_metadata = {}

    for key, value in metadata.items():

        if key in ALLOWED_METADATA_VALUES:

            if (
                not isinstance(value, str)
                or value not in ALLOWED_METADATA_VALUES[key]
            ):

                raise AuditServiceError(
                    "Invalid audit metadata value."
                )

        elif key == "attempt_count":

            if (
                type(value) is not int
                or not 0 <= value <= 5
            ):

                raise AuditServiceError(
                    "Invalid audit attempt count."
                )

        elif key == "retry_after_seconds":

            if (
                type(value) is not int
                or not 0 <= value <= 3600
            ):

                raise AuditServiceError(
                    "Invalid retry duration."
                )

        elif key == "simulation":

            if type(value) is not bool:

                raise AuditServiceError(
                    "Invalid simulation flag."
                )

        else:

            raise AuditServiceError(
                "Unsupported audit metadata field."
            )

        safe_metadata[key] = value

    return safe_metadata


# ==========================================
# IP address validation
# ==========================================

def normalize_ip_address(
    value: str | None,
) -> str | None:

    if value is None:
        return None

    try:

        return str(ip_address(value))

    except (ValueError, TypeError):

        raise AuditServiceError(
            "Invalid IP address."
        ) from None


# ==========================================
# Identifier validation
# ==========================================

def validate_identifier(
    value: int | None,
) -> None:

    if value is None:
        return

    if (
        type(value) is not int
        or not 1 <= value <= 9223372036854775807
    ):

        raise AuditServiceError(
            "Invalid audit identifier."
        )


# ==========================================
# Session and access grant consistency
# ==========================================

def validate_audit_context(
    db: DBSession,
    *,
    actor_type: ActorType,
    actor_patient_id: int | None,
    actor_doctor_id: int | None,
    target_patient_id: int | None,
    hospital_id: int | None,
    session_id: int | None,
    access_grant_id: int | None,
) -> None:

    if session_id is not None:

        session = db.get(Session, session_id)

        if session is None:

            raise AuditServiceError(
                "Audit session does not exist."
            )

        if actor_type == "patient":

            if (
                session.role != "patient"
                or session.patient_id != actor_patient_id
            ):

                raise AuditServiceError(
                    "Audit patient session mismatch."
                )

        elif actor_type == "doctor":

            if (
                session.role != "doctor"
                or session.doctor_id != actor_doctor_id
            ):

                raise AuditServiceError(
                    "Audit doctor session mismatch."
                )

        elif actor_type == "anonymous":

            raise AuditServiceError(
                "Anonymous actor cannot own a session."
            )

    if access_grant_id is not None:

        grant = db.get(
            PatientAccessGrant,
            access_grant_id,
        )

        if grant is None:

            raise AuditServiceError(
                "Audit access grant does not exist."
            )

        if (
            grant.patient_id != target_patient_id
            or grant.hospital_id != hospital_id
            or grant.session_id != session_id
        ):

            raise AuditServiceError(
                "Audit access grant context mismatch."
            )

        if (
            actor_type == "doctor"
            and grant.doctor_id != actor_doctor_id
        ):

            raise AuditServiceError(
                "Audit access grant doctor mismatch."
            )

        if actor_type not in ("doctor", "system"):

            raise AuditServiceError(
                "Invalid access grant audit actor."
            )


# ==========================================
# Create audit event
# ==========================================

def create_audit_log(
    db: DBSession,
    *,
    actor_type: ActorType,
    action: AuditAction,
    outcome: AuditOutcome,
    actor_patient_id: int | None = None,
    actor_doctor_id: int | None = None,
    target_patient_id: int | None = None,
    hospital_id: int | None = None,
    session_id: int | None = None,
    access_grant_id: int | None = None,
    resource_type: str | None = None,
    resource_id: int | None = None,
    client_ip: str | None = None,
    request_id: str | None = None,
    event_metadata: dict | None = None,
) -> AuditLog:

    validate_actor(
        actor_type=actor_type,
        actor_patient_id=actor_patient_id,
        actor_doctor_id=actor_doctor_id,
    )

    if not isinstance(action, AuditAction):

        raise AuditServiceError(
            "Unsupported audit action."
        )

    if outcome not in (
        "success",
        "failure",
        "denied",
    ):

        raise AuditServiceError(
            "Invalid audit outcome."
        )

    for identifier in (
        actor_patient_id,
        actor_doctor_id,
        target_patient_id,
        hospital_id,
        session_id,
        access_grant_id,
        resource_id,
    ):

        validate_identifier(identifier)

    if (
        resource_type is not None
        and resource_type not in ALLOWED_RESOURCE_TYPES
    ):

        raise AuditServiceError(
            "Invalid audit resource type."
        )

    if (
        resource_id is not None
        and resource_type is None
    ):

        raise AuditServiceError(
            "Resource ID requires a resource type."
        )

    safe_metadata = validate_event_metadata(
        event_metadata
    )

    safe_ip = normalize_ip_address(client_ip)

    safe_request_id = validate_request_id(
        request_id
    )

    validate_audit_context(
        db,
        actor_type=actor_type,
        actor_patient_id=actor_patient_id,
        actor_doctor_id=actor_doctor_id,
        target_patient_id=target_patient_id,
        hospital_id=hospital_id,
        session_id=session_id,
        access_grant_id=access_grant_id,
    )

    description = (
        f"{action.value.replace('_', ' ').capitalize()}"
        f": {outcome}."
    )

    audit_log = AuditLog(
        actor_type=actor_type,
        actor_patient_id=actor_patient_id,
        actor_doctor_id=actor_doctor_id,
        target_patient_id=target_patient_id,
        hospital_id=hospital_id,
        session_id=session_id,
        access_grant_id=access_grant_id,
        action=action.value,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        description=description,
        ip_address=safe_ip,
        user_agent=None,
        request_id=safe_request_id,
        event_metadata=safe_metadata,
        created_at=utc_now(),
    )

    db.add(audit_log)
    db.flush()

    return audit_log
