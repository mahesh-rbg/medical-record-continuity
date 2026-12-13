
import logging

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    Response,
    status,
)

from app.core.config import get_settings

from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
)

from app.dependencies.csrf import (
    CSRFProtectedSession,
)

from app.dependencies.hospital import (
    AuthorizedHospital,
)

from app.schemas.patient_registration import (
    PatientRegistrationRequest,
    PatientRegistrationResponse,
)

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)

from app.services.patient_registration_service import (
    register_patient,
    DuplicatePatientError,
    PatientCodeGenerationError,
)


logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(
    prefix="/api/doctor/hospitals",
    tags=["Doctor Patient Registration"],
)


@router.post(
    "/{hospital_id}/patients/register",
    response_model=PatientRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_new_patient(
    data: PatientRegistrationRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    context: AuthorizedHospital,
    csrf_session: CSRFProtectedSession,
):

    response.headers["Cache-Control"] = "no-store"

    if settings.APP_ENV not in (
        "development",
        "testing",
    ):

        raise HTTPException(
            status_code=403,
            detail=(
                "Fictional patient registration "
                "is unavailable in this environment."
            ),
            headers={"Cache-Control": "no-store"},
        )

    if csrf_session.id != session.id:

        raise HTTPException(
            status_code=403,
            detail="Permission denied.",
            headers={"Cache-Control": "no-store"},
        )

    try:

        result = register_patient(
            db,
            data=data,
            doctor=context.doctor,
            hospital=context.hospital,
            session=session,
            client_ip=get_client_ip(request),
            request_id=get_request_id(request),
        )

        db.commit()

        return result

    except DuplicatePatientError as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=str(exc),
            headers={"Cache-Control": "no-store"},
        ) from exc

    except PatientCodeGenerationError as exc:

        db.rollback()

        raise HTTPException(
            status_code=503,
            detail=(
                "Registration is temporarily "
                "unavailable. Please try again."
            ),
            headers={"Cache-Control": "no-store"},
        ) from exc

    except Exception as exc:

        db.rollback()

        logger.error(
            "Patient registration failed. "
            "Exception type: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="Patient registration failed.",
            headers={"Cache-Control": "no-store"},
        ) from exc
