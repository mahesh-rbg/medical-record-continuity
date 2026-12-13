
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Path, Request
from sqlalchemy import select

from app.database.mixins import utc_now

from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
    permission_denied,
    record_security_denial,
)

from app.models import (
    Doctor,
    DoctorHospital,
    Hospital,
    Patient,
    PatientAccessGrant,
    Session,
)

from app.services.patient_access_service import (
    get_locked_access_grant,
)


@dataclass(frozen=True, slots=True)
class ClinicalContext:
    session: Session
    grant: PatientAccessGrant
    patient: Patient
    doctor: Doctor
    hospital: Hospital
    affiliation: DoctorHospital


def require_clinical_access(
    grant_id: Annotated[
        int,
        Path(
            gt=0,
            le=9223372036854775807,
        ),
    ],
    request: Request,
    db: DatabaseSession,
    session: DoctorSession,
) -> ClinicalContext:

    def deny():
        db.rollback()

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    grant = get_locked_access_grant(
        db,
        session=session,
        grant_id=grant_id,
    )

    if grant is None:
        deny()

    # Refresh and lock the patient identity.
    patient = db.scalar(
        select(Patient)
        .where(
            Patient.id == grant.patient_id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    # Refresh the doctor's current eligibility.
    doctor = db.scalar(
        select(Doctor)
        .where(
            Doctor.id == grant.doctor_id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    hospital = db.scalar(
        select(Hospital)
        .where(
            Hospital.id == grant.hospital_id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    affiliation = db.scalar(
        select(DoctorHospital)
        .where(
            DoctorHospital.doctor_id
            == grant.doctor_id,

            DoctorHospital.hospital_id
            == grant.hospital_id,
        )
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    now = utc_now()

    if (
        patient is None
        or not patient.is_active
        or not patient.dummy_aadhaar.startswith(
            "0000"
        )
        or doctor is None
        or not doctor.is_active
        or not doctor.is_verified
        or hospital is None
        or not hospital.is_active
        or affiliation is None
        or not affiliation.is_active
        or session.role != "doctor"
        or session.doctor_id != grant.doctor_id
        or session.id != grant.session_id
        or session.revoked_at is not None
        or session.expires_at <= now
        or grant.revoked_at is not None
        or grant.expires_at <= now
    ):
        deny()

    return ClinicalContext(
        session=session,
        grant=grant,
        patient=patient,
        doctor=doctor,
        hospital=hospital,
        affiliation=affiliation,
    )


AuthorizedClinicalAccess = Annotated[
    ClinicalContext,
    Depends(require_clinical_access),
]
