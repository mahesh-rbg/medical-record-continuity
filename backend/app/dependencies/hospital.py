
from dataclasses import dataclass

from typing import Annotated

from fastapi import (
    Depends,
    Path,
    Request,
)

from sqlalchemy import select

from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.doctor_hospital import DoctorHospital

from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
    CurrentDoctor,
    permission_denied,
    record_security_denial,
)


# ==========================================
# Authorized hospital context
# ==========================================

@dataclass(
    frozen=True,
    slots=True,
)
class HospitalContext:

    doctor: Doctor

    hospital: Hospital

    affiliation: DoctorHospital


# ==========================================
# Validate doctor hospital affiliation
# ==========================================

def require_hospital_access(
    hospital_id: Annotated[
        int,
        Path(
            gt=0,
            le=9223372036854775807,
        ),
    ],
    request: Request,
    db: DatabaseSession,
    session: DoctorSession,
    doctor: CurrentDoctor,
) -> HospitalContext:

    statement = (
        select(
            DoctorHospital,
            Hospital,
        )
        .join(
            Hospital,
            DoctorHospital.hospital_id
            == Hospital.id,
        )
        .where(
            DoctorHospital.doctor_id
            == doctor.id,

            DoctorHospital.hospital_id
            == hospital_id,

            DoctorHospital.is_active.is_(True),

            Hospital.is_active.is_(True),
        )
    )

    row = db.execute(
        statement
    ).one_or_none()

    if row is None:

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="invalid_affiliation",
        )

        raise permission_denied()

    affiliation, hospital = row

    return HospitalContext(
        doctor=doctor,
        hospital=hospital,
        affiliation=affiliation,
    )


AuthorizedHospital = Annotated[
    HospitalContext,
    Depends(require_hospital_access),
]
