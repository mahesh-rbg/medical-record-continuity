
from fastapi import (
    APIRouter,
    Response,
)

from app.models.patient import Patient
from app.models.doctor import Doctor

from app.schemas.auth import (
    SessionStatusResponse,
    PatientIdentityResponse,
    DoctorIdentityResponse,
    HospitalAffiliationResponse,
    MessageResponse,
)

from app.dependencies.auth import (
    DatabaseSession,
    OptionalSession,
    CurrentPatient,
    CurrentDoctor,
    authentication_required,
)

from app.dependencies.csrf import (
    CSRFProtectedSession,
)

from app.dependencies.hospital import (
    AuthorizedHospital,
)

from app.services.auth_service import (
    get_doctor_hospital_affiliations,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Session and Authorization"],
)


# ==========================================
# Check current authentication status
# ==========================================

@router.get(
    "/session",
    response_model=SessionStatusResponse,
)
def get_session_status(
    response: Response,
    db: DatabaseSession,
    session: OptionalSession,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    if session is None:

        return SessionStatusResponse(
            authenticated=False,
        )

    if session.role == "patient":

        patient = db.get(
            Patient,
            session.patient_id,
        )

        if patient is None:

            return SessionStatusResponse(
                authenticated=False,
            )

        return SessionStatusResponse(
            authenticated=True,
            role="patient",
            expires_at=session.expires_at,
            patient=PatientIdentityResponse(
                patient_code=patient.patient_code,
                full_name=patient.full_name,
            ),
        )

    if session.role == "doctor":

        doctor = db.get(
            Doctor,
            session.doctor_id,
        )

        if doctor is None:

            return SessionStatusResponse(
                authenticated=False,
            )

        return SessionStatusResponse(
            authenticated=True,
            role="doctor",
            expires_at=session.expires_at,
            doctor=DoctorIdentityResponse(
                doctor_code=doctor.doctor_code,
                full_name=doctor.full_name,
                specialization=doctor.specialization,
                is_verified=doctor.is_verified,
            ),
        )

    return SessionStatusResponse(
        authenticated=False,
    )


# ==========================================
# Retrieve authenticated patient identity
# ==========================================

@router.get(
    "/patient/me",
    response_model=PatientIdentityResponse,
)
def get_patient_identity(
    response: Response,
    patient: CurrentPatient,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    return PatientIdentityResponse(
        patient_code=patient.patient_code,
        full_name=patient.full_name,
    )


# ==========================================
# Retrieve authenticated doctor identity
# ==========================================

@router.get(
    "/doctor/me",
    response_model=DoctorIdentityResponse,
)
def get_doctor_identity(
    response: Response,
    doctor: CurrentDoctor,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    return DoctorIdentityResponse(
        doctor_code=doctor.doctor_code,
        full_name=doctor.full_name,
        specialization=doctor.specialization,
        is_verified=doctor.is_verified,
    )


# ==========================================
# Retrieve active doctor hospital affiliations
# ==========================================

@router.get(
    "/doctor/hospitals",
    response_model=list[
        HospitalAffiliationResponse
    ],
)
def get_doctor_hospitals(
    response: Response,
    db: DatabaseSession,
    doctor: CurrentDoctor,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    hospitals = get_doctor_hospital_affiliations(
        db,
        doctor.id,
    )

    if not hospitals:

        raise authentication_required()

    return hospitals


# ==========================================
# Retrieve authorized hospital context
# ==========================================

@router.get(
    "/doctor/hospitals/{hospital_id}",
    response_model=HospitalAffiliationResponse,
)
def get_authorized_hospital(
    response: Response,
    context: AuthorizedHospital,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    hospital = context.hospital

    affiliation = context.affiliation

    return HospitalAffiliationResponse(
        hospital_id=hospital.id,
        hospital_code=hospital.hospital_code,
        hospital_name=hospital.name,
        department=affiliation.department,
        designation=affiliation.designation,
    )


# ==========================================
# Verify CSRF protection
# ==========================================

@router.post(
    "/csrf/check",
    response_model=MessageResponse,
)
def check_csrf_protection(
    response: Response,
    session: CSRFProtectedSession,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    return MessageResponse(
        message="CSRF validation successful.",
    )
