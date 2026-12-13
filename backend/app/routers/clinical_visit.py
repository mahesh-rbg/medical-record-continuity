
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
)

from app.database.mixins import utc_now

from app.dependencies.auth import (
    DatabaseSession,
    permission_denied,
    record_security_denial,
)

from app.dependencies.csrf import (
    CSRFProtectedSession,
)

from app.dependencies.clinical import (
    AuthorizedClinicalAccess,
)

from app.schemas.clinical_visit import (
    CreateVisitRequest,
    UpdateVisitRequest,
    CancelVisitRequest,
    ClinicalVisitResponse,
    VisitStatus,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.clinical_audit_service import (
    audit_clinical_operation,
)

from app.services.clinical_visit_service import (
    ClinicalVisitNotFound,
    ClinicalVisitConflict,
    create_clinical_visit,
    list_clinical_visits,
    get_clinical_visit,
    update_clinical_visit,
    cancel_clinical_visit,
    serialize_visit,
)


router = APIRouter(
    prefix="/api/doctor/clinical/{grant_id}",
    tags=["Clinical Visits"],
)


VisitCode = Annotated[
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


# ==========================================
# Transaction management
# ==========================================


def execute_clinical_operation(
    *,
    db,
    request,
    response,
    context,
    action,
    operation,
    multiple=False,
):

    response.headers[
        "Cache-Control"
    ] = "no-store"

    try:

        result = operation()

        if multiple:

            payload = [
                serialize_visit(
                    visit,
                    context,
                )
                for visit in result
            ]

            resource_id = None

        else:

            payload = serialize_visit(
                result,
                context,
            )

            resource_id = result.id

        audit_clinical_operation(
            db,
            request=request,
            context=context,
            action=action,
            resource_type="hospital_visit",
            resource_id=resource_id,
        )

        # Reject operations that exceeded
        # their authorization lifetime.
        now = utc_now()

        if (
            context.grant.expires_at <= now
            or context.session.expires_at <= now
        ):
            db.rollback()

            record_security_denial(
                db,
                request,
                session=context.session,
                reason_code="access_expired",
            )

            raise permission_denied()

        db.commit()

        return payload

    except ClinicalVisitNotFound:

        db.rollback()

        raise HTTPException(
            status_code=404,
            detail="Consultation not found.",
            headers={
                "Cache-Control": "no-store",
            },
        ) from None

    except ClinicalVisitConflict as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=str(exc),
            headers={
                "Cache-Control": "no-store",
            },
        ) from None

    except Exception:

        db.rollback()
        raise


# ==========================================
# Create consultation
# ==========================================


@router.post(
    "/visits",
    response_model=ClinicalVisitResponse,
    status_code=201,
)
def create_visit(
    data: CreateVisitRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
    context: AuthorizedClinicalAccess,
):
    return execute_clinical_operation(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.HOSPITAL_VISIT_CREATED,
        operation=lambda: create_clinical_visit(
            db,
            context=context,
            data=data,
        ),
    )


# ==========================================
# List consultations
# ==========================================


@router.get(
    "/visits",
    response_model=list[ClinicalVisitResponse],
)
def list_visits(
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: Offset = 0,
    limit: Limit = 20,
    status: VisitStatus | None = None,
):
    return execute_clinical_operation(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.HOSPITAL_VISIT_VIEWED,
        multiple=True,
        operation=lambda: list_clinical_visits(
            db,
            context=context,
            offset=offset,
            limit=limit,
            status=status,
        ),
    )


# ==========================================
# Consultation details
# ==========================================


@router.get(
    "/visits/{visit_code}",
    response_model=ClinicalVisitResponse,
)
def visit_details(
    visit_code: VisitCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
):
    return execute_clinical_operation(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.HOSPITAL_VISIT_VIEWED,
        operation=lambda: get_clinical_visit(
            db,
            context=context,
            visit_code=visit_code,
        ),
    )


# ==========================================
# Update consultation
# ==========================================


@router.patch(
    "/visits/{visit_code}",
    response_model=ClinicalVisitResponse,
)
def update_visit(
    visit_code: VisitCode,
    data: UpdateVisitRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
    context: AuthorizedClinicalAccess,
):
    return execute_clinical_operation(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.HOSPITAL_VISIT_UPDATED,
        operation=lambda: update_clinical_visit(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )


# ==========================================
# Cancel consultation
# ==========================================


@router.post(
    "/visits/{visit_code}/cancel",
    response_model=ClinicalVisitResponse,
)
def cancel_visit(
    visit_code: VisitCode,
    data: CancelVisitRequest,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
    context: AuthorizedClinicalAccess,
):
    return execute_clinical_operation(
        db=db,
        request=request,
        response=response,
        context=context,
        action=AuditAction.HOSPITAL_VISIT_CANCELLED,
        operation=lambda: cancel_clinical_visit(
            db,
            context=context,
            visit_code=visit_code,
            data=data,
        ),
    )
