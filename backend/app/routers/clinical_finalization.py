from typing import Annotated

from fastapi import (
    APIRouter,
    Path,
    Query,
    Request,
    Response,
)

from app.dependencies.auth import DatabaseSession
from app.dependencies.csrf import CSRFProtectedSession

from app.dependencies.clinical import (
    AuthorizedClinicalAccess,
)

from app.schemas.clinical_record import (
    FinalizeMedicalRecordRequest,
    AmendMedicalRecordRequest,
    ClinicalMedicalRecordResponse,
    RecordVersionResponse,
)

from app.schemas.clinical_visit import (
    ClinicalVisitResponse,
)

from app.services.audit_service import AuditAction

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_finalization_service import (
    finalize_medical_record,
    amend_medical_record,
    complete_clinical_visit,
    list_record_versions,
    get_record_version,
)


router = APIRouter(
    prefix="/api/doctor/clinical/{grant_id}/visits/{visit_code}",
    tags=["Clinical Finalization"],
)


VisitCode = Annotated[
    str,
    Path(min_length=1, max_length=30),
]

VersionNumber = Annotated[
    int,
    Path(ge=1, le=2147483647),
]

Offset = Annotated[int, Query(ge=0, le=100000)]

Limit = Annotated[int, Query(ge=1, le=100)]


@router.post(
    "/medical-record/finalize",
    response_model=ClinicalMedicalRecordResponse,
)
def finalize_record(
    visit_code: VisitCode,
    data: FinalizeMedicalRecordRequest,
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
        action=AuditAction.MEDICAL_RECORD_FINALIZED,
        resource_type="medical_record",
        operation=lambda: finalize_medical_record(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.post(
    "/medical-record/amend",
    response_model=ClinicalMedicalRecordResponse,
)
def amend_record(
    visit_code: VisitCode,
    data: AmendMedicalRecordRequest,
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
        action=AuditAction.MEDICAL_RECORD_AMENDED,
        resource_type="medical_record",
        operation=lambda: amend_medical_record(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.post(
    "/complete",
    response_model=ClinicalVisitResponse,
)
def complete_visit(
    visit_code: VisitCode,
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
        action=AuditAction.HOSPITAL_VISIT_COMPLETED,
        resource_type="hospital_visit",
        operation=lambda: complete_clinical_visit(
            db,
            context=context,
            visit_code=visit_code,
        ),
    )


@router.get(
    "/medical-record/versions",
    response_model=list[RecordVersionResponse],
)
def retrieve_versions(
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
        action=AuditAction.MEDICAL_RECORD_VIEWED,
        resource_type="medical_record",
        operation=lambda: list_record_versions(
            db,
            context=context,
            visit_code=visit_code,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/medical-record/versions/{version_number}",
    response_model=RecordVersionResponse,
)
def retrieve_version(
    visit_code: VisitCode,
    version_number: VersionNumber,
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
        operation=lambda: get_record_version(
            db,
            context=context,
            visit_code=visit_code,
            version_number=version_number,
        ),
    )