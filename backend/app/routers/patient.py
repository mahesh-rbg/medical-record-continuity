
from fastapi import APIRouter, Response

from app.dependencies.auth import (
    CurrentPatient,
    DatabaseSession,
)

from app.schemas.patient import (
    PatientProfileResponse,
    PatientDashboardResponse,
    RecentVisitResponse,
)

from app.services.patient_service import (
    get_patient_profile,
    get_patient_dashboard,
    get_recent_patient_visits,
)


router = APIRouter(
    prefix="/api/patient",
    tags=["Patient Dashboard"],
)


@router.get(
    "/profile",
    response_model=PatientProfileResponse,
)
def read_patient_profile(
    response: Response,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_profile(patient)


@router.get(
    "/dashboard",
    response_model=PatientDashboardResponse,
)
def read_patient_dashboard(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_dashboard(
        db,
        patient,
    )


@router.get(
    "/visits/recent",
    response_model=list[RecentVisitResponse],
)
def read_recent_patient_visits(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    return get_recent_patient_visits(
        db,
        patient.id,
    )
