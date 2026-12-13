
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

from app.schemas.clinical_prescription import (
    CreatePrescriptionRequest,
    UpdatePrescriptionRequest,
    IssuePrescriptionRequest,
    CancelPrescriptionRequest,
    ClinicalPrescriptionResponse,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_prescription_service import (
    create_prescription,
    list_prescriptions,
    get_prescription,
    update_prescription,
    issue_prescription,
    cancel_prescription,
)


router = APIRouter(
    prefix=(
        "/api/doctor/clinical/{grant_id}"
        "/visits/{visit_code}/prescriptions"
    ),

    tags=["Clinical Prescriptions"],
)


VisitCode = Annotated[
    str,
    Path(
        min_length=1,
        max_length=30,
    ),
]

PrescriptionCode = Annotated[
    str,
    Path(
        min_length=1,
        max_length=30,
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
    response_model=ClinicalPrescriptionResponse,
    status_code=201,
)
def create(
    visit_code: VisitCode,
    data: CreatePrescriptionRequest,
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

        action=AuditAction.PRESCRIPTION_CREATED,
        resource_type="prescription",

        operation=lambda: create_prescription(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.get(
    "",
    response_model=list[
        ClinicalPrescriptionResponse
    ],
)
def retrieve_list(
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

        action=AuditAction.PRESCRIPTION_VIEWED,
        resource_type="prescription",

        operation=lambda: list_prescriptions(
            db,
            context=context,
            visit_code=visit_code,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/{prescription_code}",
    response_model=ClinicalPrescriptionResponse,
)
def retrieve(
    visit_code: VisitCode,
    prescription_code: PrescriptionCode,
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

        action=AuditAction.PRESCRIPTION_VIEWED,
        resource_type="prescription",

        operation=lambda: get_prescription(
            db,
            context=context,
            visit_code=visit_code,
            prescription_code=prescription_code,
        ),
    )


@router.patch(
    "/{prescription_code}",
    response_model=ClinicalPrescriptionResponse,
)
def update(
    visit_code: VisitCode,
    prescription_code: PrescriptionCode,
    data: UpdatePrescriptionRequest,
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

        action=AuditAction.PRESCRIPTION_UPDATED,
        resource_type="prescription",

        operation=lambda: update_prescription(
            db,
            context=context,
            visit_code=visit_code,
            prescription_code=prescription_code,
            data=data,
        ),
    )


@router.post(
    "/{prescription_code}/issue",
    response_model=ClinicalPrescriptionResponse,
)
def issue(
    visit_code: VisitCode,
    prescription_code: PrescriptionCode,
    data: IssuePrescriptionRequest,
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

        action=AuditAction.PRESCRIPTION_ISSUED,
        resource_type="prescription",

        operation=lambda: issue_prescription(
            db,
            context=context,
            visit_code=visit_code,
            prescription_code=prescription_code,
            data=data,
        ),
    )


@router.post(
    "/{prescription_code}/cancel",
    response_model=ClinicalPrescriptionResponse,
)
def cancel(
    visit_code: VisitCode,
    prescription_code: PrescriptionCode,
    data: CancelPrescriptionRequest,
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

        action=AuditAction.PRESCRIPTION_CANCELLED,
        resource_type="prescription",

        operation=lambda: cancel_prescription(
            db,
            context=context,
            visit_code=visit_code,
            prescription_code=prescription_code,
            data=data,
        ),
    )
