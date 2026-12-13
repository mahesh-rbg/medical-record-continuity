
from typing import Annotated

from fastapi import APIRouter, Path, Request, Response

from app.core.cookies import clear_auth_cookies
from app.database.mixins import utc_now

from app.dependencies.auth import (
    DatabaseSession,
    AuthenticatedSession,
    permission_denied,
    record_security_denial,
)

from app.dependencies.csrf import CSRFProtectedSession

from app.schemas.auth import MessageResponse

from app.services.auth_service import (
    get_client_ip,
    get_request_id,
)

from app.services.audit_service import (
    AuditAction,
    create_audit_log,
)

from app.services.revocation_service import (
    revoke_patient_grant,
    revoke_all_patient_grants,
    terminate_session,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Logout and Revocation"],
)


def audit_revocation(
    db,
    request,
    session,
    *,
    action,
    grant=None,
):
    create_audit_log(
        db,
        actor_type=session.role,
        actor_patient_id=session.patient_id,
        actor_doctor_id=session.doctor_id,
        session_id=session.id,
        target_patient_id=(
            grant.patient_id if grant else None
        ),
        hospital_id=(
            grant.hospital_id if grant else None
        ),
        access_grant_id=(
            grant.id if grant else None
        ),
        action=action,
        outcome="success",
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )


def require_doctor(db, request, session):
    if session.role != "doctor":
        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()


# 1. LOGOUT

@router.post(
    "/logout",
    response_model=MessageResponse,
)
def logout(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    grants = terminate_session(
        db,
        session=session,
    )

    for grant in grants:
        audit_revocation(
            db,
            request,
            session,
            action=AuditAction.PATIENT_ACCESS_REVOKED,
            grant=grant,
        )

    audit_revocation(
        db,
        request,
        session,
        action=AuditAction.SESSION_REVOKED,
    )

    audit_revocation(
        db,
        request,
        session,
        action=AuditAction.LOGOUT,
    )

    db.commit()

    clear_auth_cookies(response)

    response.headers["Cache-Control"] = "no-store"

    return MessageResponse(
        message="Logout successful."
    )


# 2. REVOKE ALL PATIENT ACCESS GRANTS

@router.post(
    "/doctor/patient-access/grants/revoke-all",
    response_model=MessageResponse,
)
def revoke_all_grants(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    require_doctor(db, request, session)

    grants = revoke_all_patient_grants(
        db,
        session=session,
    )

    for grant in grants:
        audit_revocation(
            db,
            request,
            session,
            action=AuditAction.PATIENT_ACCESS_REVOKED,
            grant=grant,
        )

    db.commit()

    response.headers["Cache-Control"] = "no-store"

    return MessageResponse(
        message="All patient access grants revoked."
    )


# 3. REVOKE INDIVIDUAL GRANT

@router.post(
    "/doctor/patient-access/grants/{grant_id}/revoke",
    response_model=MessageResponse,
)
def revoke_grant(
    grant_id: Annotated[
        int,
        Path(gt=0, le=9223372036854775807),
    ],
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: CSRFProtectedSession,
):
    require_doctor(db, request, session)

    grant = revoke_patient_grant(
        db,
        session=session,
        grant_id=grant_id,
    )

    if grant is None:
        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    audit_revocation(
        db,
        request,
        session,
        action=AuditAction.PATIENT_ACCESS_REVOKED,
        grant=grant,
    )

    db.commit()

    response.headers["Cache-Control"] = "no-store"

    return MessageResponse(
        message="Patient access grant revoked."
    )


# 4. SESSION EXPIRATION STATUS

@router.get("/session/expiry")
def session_expiry(
    response: Response,
    session: AuthenticatedSession,
):
    response.headers["Cache-Control"] = "no-store"

    remaining = max(
        0,
        int(
            (
                session.expires_at - utc_now()
            ).total_seconds()
        ),
    )

    return {
        "authenticated": True,
        "role": session.role,
        "expires_at": (
            session.expires_at.isoformat() + "Z"
        ),
        "remaining_seconds": remaining,
    }
