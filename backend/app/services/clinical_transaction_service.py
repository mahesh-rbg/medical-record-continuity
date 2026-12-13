
from collections.abc import Callable
from typing import TypeVar

from fastapi import (
    HTTPException,
    Request,
    Response,
)

from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.auth import (
    permission_denied,
    record_security_denial,
)

from app.dependencies.clinical import (
    ClinicalContext,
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
)


T = TypeVar("T")


def execute_clinical_transaction(
    *,
    db: DBSession,
    request: Request,
    response: Response,
    context: ClinicalContext,
    action: AuditAction,
    resource_type: str,
    operation: Callable[[], tuple[T, int | None]],
) -> T:

    response.headers[
        "Cache-Control"
    ] = "no-store"

    try:

        payload, resource_id = operation()

        audit_clinical_operation(
            db,
            request=request,
            context=context,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
        )

        now = utc_now()

        if (
            context.grant.revoked_at is not None
            or context.session.revoked_at is not None
            or context.grant.expires_at <= now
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
            detail="Clinical resource not found.",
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
