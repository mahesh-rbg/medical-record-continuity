
from typing import Annotated

from fastapi import (
    APIRouter,
    Path,
    Query,
    Request,
    Response,
)

from app.dependencies.auth import (
    DatabaseSession,
)

from app.dependencies.csrf import (
    CSRFProtectedSession,
)

from app.dependencies.clinical import (
    AuthorizedClinicalAccess,
)

from app.schemas.clinical_vital import (
    CreateVitalSignRequest,
    ClinicalVitalSignResponse,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_vital_service import (
    create_vital_sign,
    list_vital_signs,
    get_vital_sign,
)


router = APIRouter(
    prefix=(
        "/api/doctor/clinical/{grant_id}"
        "/visits/{visit_code}/vital-signs"
    ),
    tags=["Clinical Vital Signs"],
)


VisitCode = Annotated[
    str,
    Path(
        min_length=1,
        max_length=30,
    ),
]

VitalID = Annotated[
    int,
    Path(
        gt=0,
        le=9223372036854775807,
    ),
]

Offset = Annotated[
    int,
    Query(ge=0, le=100000),
]

Limit = Annotated[
    int,
    Query(ge=1, le=100),
]


@router.post(
    "",
    response_model=ClinicalVitalSignResponse,
    status_code=201,
)
def record_measurement(
    visit_code: VisitCode,
    data: CreateVitalSignRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
    context: AuthorizedClinicalAccess,
):

    return execute_clinical_transaction(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.VITAL_SIGN_CREATED,
        resource_type="vital_sign",

        operation=lambda: create_vital_sign(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.get(
    "",
    response_model=list[
        ClinicalVitalSignResponse
    ],
)
def measurement_history(
    visit_code: VisitCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):

    return execute_clinical_transaction(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.VITAL_SIGN_VIEWED,
        resource_type="vital_sign",

        operation=lambda: list_vital_signs(
            db,
            context=context,
            visit_code=visit_code,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/{vital_id}",
    response_model=ClinicalVitalSignResponse,
)
def measurement_details(
    visit_code: VisitCode,
    vital_id: VitalID,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
):

    return execute_clinical_transaction(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.VITAL_SIGN_VIEWED,
        resource_type="vital_sign",

        operation=lambda: get_vital_sign(
            db,
            context=context,
            visit_code=visit_code,
            vital_id=vital_id,
        ),
    )
