
from hmac import compare_digest

from typing import Annotated

from fastapi import (
    Depends,
    HTTPException,
    Request,
    status,
)

from app.core.config import settings

from app.models.session import Session

from app.dependencies.auth import (
    DatabaseSession,
    AuthenticatedSession,
    record_security_denial,
)

from app.services.audit_service import (
    AuditAction,
)

from app.services.session_service import (
    validate_csrf_token,
)


# ==========================================
# Safe HTTP methods
# ==========================================

SAFE_HTTP_METHODS = frozenset({
    "GET",
    "HEAD",
    "OPTIONS",
})


# ==========================================
# CSRF validation
# ==========================================

def require_csrf_protection(
    request: Request,
    db: DatabaseSession,
    session: AuthenticatedSession,
) -> Session:

    if request.method.upper() in SAFE_HTTP_METHODS:

        return session

    csrf_cookie = request.cookies.get(
        settings.CSRF_COOKIE_NAME
    )

    csrf_header = request.headers.get(
        settings.CSRF_HEADER_NAME
    )

    valid = (
        isinstance(csrf_cookie, str)
        and isinstance(csrf_header, str)
        and 0 < len(csrf_cookie) <= 128
        and 0 < len(csrf_header) <= 128
        and csrf_cookie.isascii()
        and csrf_header.isascii()
        and compare_digest(
            csrf_cookie,
            csrf_header,
        )
        and validate_csrf_token(
            session,
            csrf_header,
        )
    )

    if not valid:

        record_security_denial(
            db,
            request,
            session=session,
            action=(
                AuditAction.CSRF_VALIDATION_FAILED
            ),
            reason_code="invalid_csrf",
        )

        raise HTTPException(
            status_code=(
                status.HTTP_403_FORBIDDEN
            ),
            detail="CSRF validation failed.",
            headers={
                "Cache-Control": "no-store",
            },
        )

    return session


CSRFProtectedSession = Annotated[
    Session,
    Depends(require_csrf_protection),
]
