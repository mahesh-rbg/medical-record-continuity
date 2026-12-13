
import secrets

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Patient,
    Doctor,
    Hospital,
)

from app.models import Session as AuthSession

from app.schemas.patient_registration import (
    PatientRegistrationRequest,
    PatientRegistrationResponse,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)


class PatientRegistrationError(Exception):
    pass


class DuplicatePatientError(
    PatientRegistrationError
):
    pass


class PatientCodeGenerationError(
    PatientRegistrationError
):
    pass


def generate_patient_code(
    db: Session,
) -> str:

    for _ in range(10):

        patient_code = (
            "PAT"
            + secrets.token_hex(8).upper()
        )

        existing = db.scalar(
            select(Patient.id).where(
                Patient.patient_code
                == patient_code
            )
        )

        if existing is None:
            return patient_code

    raise PatientCodeGenerationError(
        "Unable to generate patient identifier."
    )


def mask_aadhaar(value: str) -> str:

    return f"XXXX-XXXX-{value[-4:]}"


def register_patient(
    db: Session,
    *,
    data: PatientRegistrationRequest,
    doctor: Doctor,
    hospital: Hospital,
    session: AuthSession,
    client_ip: str | None = None,
    request_id: str | None = None,
) -> PatientRegistrationResponse:

    existing_patient = db.scalar(
        select(Patient.id).where(
            Patient.dummy_aadhaar
            == data.dummy_aadhaar
        )
    )

    if existing_patient is not None:

        raise DuplicatePatientError(
            "Patient registration could not be "
            "completed. Use patient verification "
            "for an existing patient."
        )

    patient = Patient(
        patient_code=generate_patient_code(db),
        dummy_aadhaar=data.dummy_aadhaar,
        full_name=data.full_name,
        date_of_birth=data.date_of_birth,
        gender=data.gender,
        blood_group=data.blood_group,
        phone_number=data.phone_number,
        email=data.email,
        address=data.address,
        city=data.city,
        state=data.state,
        postal_code=data.postal_code,
        emergency_contact_name=(
            data.emergency_contact_name
        ),
        emergency_contact_phone=(
            data.emergency_contact_phone
        ),
        is_active=True,
    )

    try:

        with db.begin_nested():

            db.add(patient)
            db.flush()

            create_audit_log(
                db,
                actor_type="doctor",
                action=AuditAction.PATIENT_REGISTERED,
                outcome="success",
                actor_doctor_id=doctor.id,
                target_patient_id=patient.id,
                hospital_id=hospital.id,
                session_id=session.id,
                resource_type="patient",
                resource_id=patient.id,
                client_ip=client_ip,
                request_id=request_id,
            )

    except IntegrityError as exc:

        error_code = getattr(
            exc.orig,
            "args",
            (None,),
        )[0]

        if error_code == 1062:

            existing_patient = db.scalar(
                select(Patient.id).where(
                    Patient.dummy_aadhaar
                    == data.dummy_aadhaar
                ).with_for_update()
            )

            if existing_patient is not None:

                raise DuplicatePatientError(
                    "Patient registration could not "
                    "be completed. Use patient "
                    "verification for an existing "
                    "patient."
                ) from exc

            raise PatientCodeGenerationError(
                "Unable to allocate patient identifier."
            ) from exc

        raise

    return PatientRegistrationResponse(
        patient_code=patient.patient_code,
        full_name=patient.full_name,
        masked_aadhaar=mask_aadhaar(
            patient.dummy_aadhaar
        ),
        hospital_id=hospital.id,
        registered_at=patient.created_at,
        access_granted=False,
        message=(
            "Patient registered successfully. "
            "Patient verification is required "
            "before accessing clinical records."
        ),
    )
