
from typing import Annotated

from fastapi import (
    APIRouter,
    Path,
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

from app.schemas.clinical_record import (
    CreateMedicalRecordRequest,
    UpdateMedicalRecordRequest,
    ClinicalMedicalRecordResponse,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_record_service import (
    create_medical_record,
    get_medical_record,
    update_medical_record,
)


router = APIRouter(
    prefix=(
        "/api/doctor/clinical/{grant_id}"
        "/visits/{visit_code}/medical-record"
    ),
    tags=["Clinical Medical Records"],
)


VisitCode = Annotated[
    str,
    Path(
        min_length=1,
        max_length=30,
    ),
]


@router.post(
    "",
    response_model=ClinicalMedicalRecordResponse,
    status_code=201,
)
def create_record(
    visit_code: VisitCode,
    data: CreateMedicalRecordRequest,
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

        action=AuditAction.MEDICAL_RECORD_CREATED,
        resource_type="medical_record",

        operation=lambda: create_medical_record(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.get(
    "",
    response_model=ClinicalMedicalRecordResponse,
)
def retrieve_record(
    visit_code: VisitCode,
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

        action=AuditAction.MEDICAL_RECORD_VIEWED,
        resource_type="medical_record",

        operation=lambda: get_medical_record(
            db,
            context=context,
            visit_code=visit_code,
        ),
    )


@router.patch(
    "",
    response_model=ClinicalMedicalRecordResponse,
)
def edit_record(
    visit_code: VisitCode,
    data: UpdateMedicalRecordRequest,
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

        action=AuditAction.MEDICAL_RECORD_UPDATED,
        resource_type="medical_record",

        operation=lambda: update_medical_record(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )
