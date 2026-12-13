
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

from app.schemas.clinical_lab import (
    CreateLabOrderRequest,
    UpdateLabOrderRequest,
    LabTransitionRequest,
    CompleteLabReportRequest,
    CancelLabOrderRequest,
    ClinicalLabReportResponse,
    LabStatus,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_lab_service import (
    create_lab_order,
    list_lab_reports,
    get_lab_report,
    update_lab_order,
    collect_lab_sample,
    process_lab_report,
    complete_lab_report,
    cancel_lab_order,
)


router = APIRouter(
    prefix=(
        "/api/doctor/clinical/{grant_id}"
        "/visits/{visit_code}/lab-reports"
    ),

    tags=["Clinical Laboratory Reports"],
)


VisitCode = Annotated[
    str,
    Path(
        min_length=1,
        max_length=30,
    ),
]

ReportCode = Annotated[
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
    response_model=ClinicalLabReportResponse,
    status_code=201,
)
def create(
    visit_code: VisitCode,
    data: CreateLabOrderRequest,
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

        action=AuditAction.LAB_REPORT_ORDERED,
        resource_type="lab_report",

        operation=lambda: create_lab_order(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


@router.get(
    "",
    response_model=list[
        ClinicalLabReportResponse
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
    status: LabStatus | None = None,
):

    return execute_clinical_transaction(
        db=db,
        request=request,
        response=response,
        context=context,

        action=AuditAction.LAB_REPORT_VIEWED,
        resource_type="lab_report",

        operation=lambda: list_lab_reports(
            db,
            context=context,
            visit_code=visit_code,
            offset=offset,
            limit=limit,
            status=status,
        ),
    )


@router.get(
    "/{report_code}",
    response_model=ClinicalLabReportResponse,
)
def retrieve(
    visit_code: VisitCode,
    report_code: ReportCode,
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

        action=AuditAction.LAB_REPORT_VIEWED,
        resource_type="lab_report",

        operation=lambda: get_lab_report(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
        ),
    )


@router.patch(
    "/{report_code}",
    response_model=ClinicalLabReportResponse,
)
def update(
    visit_code: VisitCode,
    report_code: ReportCode,
    data: UpdateLabOrderRequest,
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

        action=AuditAction.LAB_REPORT_UPDATED,
        resource_type="lab_report",

        operation=lambda: update_lab_order(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
            data=data,
        ),
    )


@router.post(
    "/{report_code}/collect-sample",
    response_model=ClinicalLabReportResponse,
)
def collect_sample(
    visit_code: VisitCode,
    report_code: ReportCode,
    data: LabTransitionRequest,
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

        action=AuditAction.LAB_SAMPLE_COLLECTED,
        resource_type="lab_report",

        operation=lambda: collect_lab_sample(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
            data=data,
        ),
    )


@router.post(
    "/{report_code}/process",
    response_model=ClinicalLabReportResponse,
)
def process(
    visit_code: VisitCode,
    report_code: ReportCode,
    data: LabTransitionRequest,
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

        action=AuditAction.LAB_REPORT_PROCESSING,
        resource_type="lab_report",

        operation=lambda: process_lab_report(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
            data=data,
        ),
    )


@router.post(
    "/{report_code}/complete",
    response_model=ClinicalLabReportResponse,
)
def complete(
    visit_code: VisitCode,
    report_code: ReportCode,
    data: CompleteLabReportRequest,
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

        action=AuditAction.LAB_REPORT_COMPLETED,
        resource_type="lab_report",

        operation=lambda: complete_lab_report(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
            data=data,
        ),
    )


@router.post(
    "/{report_code}/cancel",
    response_model=ClinicalLabReportResponse,
)
def cancel(
    visit_code: VisitCode,
    report_code: ReportCode,
    data: CancelLabOrderRequest,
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

        action=AuditAction.LAB_REPORT_CANCELLED,
        resource_type="lab_report",

        operation=lambda: cancel_lab_order(
            db,
            context=context,
            visit_code=visit_code,
            report_code=report_code,
            data=data,
        ),
    )
