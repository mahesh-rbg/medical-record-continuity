
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.models import (
    Doctor,
    Hospital,
    HospitalVisit,
    Patient,
    PatientAccessGrant,
)

from app.schemas.patient_workspace import (
    PatientWorkspaceResponse,
    WorkspaceAccessResponse,
)

from app.services.patient_service import (
    get_patient_profile,
    get_patient_dashboard,
)


# ==================================================
# 1. WORKSPACE EXCEPTIONS
# ==================================================


class PatientWorkspaceError(ValueError):
    pass


# ==================================================
# 2. RETRIEVE VERIFIED PATIENT
# ==================================================


def get_workspace_patient(
    db: DBSession,
    grant: PatientAccessGrant,
) -> Patient:

    patient = db.get(
        Patient,
        grant.patient_id,
    )

    if (
        patient is None
        or not patient.is_active
        or not patient.dummy_aadhaar.startswith("0000")
    ):
        raise PatientWorkspaceError(
            "Patient workspace unavailable."
        )

    return patient


# ==================================================
# 3. COUNT DISTINCT HOSPITALS VISITED
# ==================================================


def get_hospitals_visited_count(
    db: DBSession,
    patient_id: int,
) -> int:

    statement = (
        select(
            func.count(
                distinct(HospitalVisit.hospital_id)
            )
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
    )

    return int(
        db.scalar(statement) or 0
    )


# ==================================================
# 4. BUILD ACCESS CONTEXT
# ==================================================


def get_workspace_access_context(
    db: DBSession,
    grant: PatientAccessGrant,
) -> WorkspaceAccessResponse:

    doctor = db.get(
        Doctor,
        grant.doctor_id,
    )

    hospital = db.get(
        Hospital,
        grant.hospital_id,
    )

    if (
        doctor is None
        or not doctor.is_active
        or not doctor.is_verified
        or hospital is None
        or not hospital.is_active
    ):
        raise PatientWorkspaceError(
            "Patient workspace unavailable."
        )

    now = utc_now()

    if (
        grant.revoked_at is not None
        or grant.expires_at <= now
    ):
        raise PatientWorkspaceError(
            "Patient access expired or revoked."
        )

    remaining_seconds = max(
        0,
        int(
            (
                grant.expires_at - now
            ).total_seconds()
        ),
    )

    return WorkspaceAccessResponse(
        grant_id=grant.id,
        doctor_code=doctor.doctor_code,
        doctor_name=doctor.full_name,
        hospital_id=hospital.id,
        hospital_code=hospital.hospital_code,
        hospital_name=hospital.name,
        verification_method=grant.verification_method,
        access_reason=grant.access_reason,
        granted_at=grant.created_at,
        expires_at=grant.expires_at,
        remaining_seconds=remaining_seconds,
        access_mode="read_only",
    )


# ==================================================
# 5. BUILD VERIFIED PATIENT WORKSPACE
# ==================================================


def get_patient_workspace(
    db: DBSession,
    grant: PatientAccessGrant,
) -> PatientWorkspaceResponse:

    patient = get_workspace_patient(
        db,
        grant,
    )

    access = get_workspace_access_context(
        db,
        grant,
    )

    profile = get_patient_profile(patient)

    dashboard = get_patient_dashboard(
        db,
        patient,
    )

    hospitals_visited = get_hospitals_visited_count(
        db,
        patient.id,
    )

    return PatientWorkspaceResponse(
        access=access,
        patient=profile,
        counts=dashboard.counts,
        recent_visits=dashboard.recent_visits,
        hospitals_visited=hospitals_visited,
        data_status=dashboard.data_status,
        generated_at=utc_now(),
    )
