
from fastapi import APIRouter, Response

from app.dependencies.auth import (
    CurrentDoctor,
    DatabaseSession,
    DoctorSession,
)

from app.dependencies.hospital import (
    AuthorizedHospital,
)

from app.schemas.doctor import (
    DoctorProfileResponse,
    DoctorHospitalResponse,
    DoctorDashboardResponse,
    DoctorAccessSummaryResponse,
)

from app.services.doctor_service import (
    get_doctor_profile,
    get_doctor_hospitals,
    get_doctor_dashboard,
    get_doctor_active_patients,
)


router = APIRouter(
    prefix="/api/doctor",
    tags=["Doctor Portal"],
)


# ============================================================
# DOCTOR PROFILE
# ============================================================

@router.get(
    "/profile",
    response_model=DoctorProfileResponse,
)
def doctor_profile(
    response: Response,
    doctor: CurrentDoctor,
):
    response.headers["Cache-Control"] = "no-store"

    return get_doctor_profile(doctor)


# ============================================================
# AUTHORIZED HOSPITALS
# ============================================================

@router.get(
    "/hospitals",
    response_model=list[DoctorHospitalResponse],
)
def doctor_hospitals(
    response: Response,
    db: DatabaseSession,
    doctor: CurrentDoctor,
):
    response.headers["Cache-Control"] = "no-store"

    return get_doctor_hospitals(
        db,
        doctor.id,
    )


# ============================================================
# HOSPITAL-SPECIFIC DASHBOARD
# ============================================================

@router.get(
    "/hospitals/{hospital_id}/dashboard",
    response_model=DoctorDashboardResponse,
)
def doctor_dashboard(
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    context: AuthorizedHospital,
):
    response.headers["Cache-Control"] = "no-store"

    return get_doctor_dashboard(
        db,
        doctor=context.doctor,
        hospital=context.hospital,
        affiliation=context.affiliation,
        session=session,
    )


# ============================================================
# ACTIVE PATIENT ACCESS GRANTS
# ============================================================

@router.get(
    "/hospitals/{hospital_id}/active-patients",
    response_model=list[DoctorAccessSummaryResponse],
)
def doctor_active_patients(
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    context: AuthorizedHospital,
):
    response.headers["Cache-Control"] = "no-store"

    return get_doctor_active_patients(
        db,
        session=session,
        hospital_id=context.hospital.id,
    )
