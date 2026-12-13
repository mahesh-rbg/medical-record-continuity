
from typing import Annotated

from fastapi import (
    APIRouter,
    Query,
    Response,
)

from app.dependencies.auth import (
    CurrentPatient,
    DatabaseSession,
)

from app.schemas.patient_care import (
    AppointmentResponse,
    ReferralResponse,
    FollowUpResponse,
    VitalSignResponse,
    HealthTrendsResponse,
    PatientAllergyResponse,
    PatientAccessHistoryResponse,
)

from app.services.patient_care_service import (
    get_patient_appointments,
    get_patient_referrals,
    get_patient_follow_ups,
    get_patient_vital_signs,
    get_patient_health_trends,
    get_patient_allergies,
    get_patient_access_history,
)


router = APIRouter(
    prefix="/api/patient",
    tags=["Patient Care and Continuity"],
)


PageOffset = Annotated[
    int,
    Query(ge=0, le=100000),
]

PageLimit = Annotated[
    int,
    Query(ge=1, le=100),
]

TrendLimit = Annotated[
    int,
    Query(ge=1, le=500),
]


@router.get(
    "/appointments",
    response_model=list[AppointmentResponse],
)
def read_patient_appointments(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_appointments(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/referrals",
    response_model=list[ReferralResponse],
)
def read_patient_referrals(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_referrals(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/follow-ups",
    response_model=list[FollowUpResponse],
)
def read_patient_follow_ups(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_follow_ups(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/vital-signs",
    response_model=list[VitalSignResponse],
)
def read_patient_vital_signs(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_vital_signs(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/health-trends",
    response_model=HealthTrendsResponse,
)
def read_patient_health_trends(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    limit: TrendLimit = 100,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_health_trends(
        db,
        patient.id,
        limit=limit,
    )


@router.get(
    "/allergies",
    response_model=list[PatientAllergyResponse],
)
def read_patient_allergies(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_allergies(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/access-history",
    response_model=list[
        PatientAccessHistoryResponse
    ],
)
def read_patient_access_history(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_access_history(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )
