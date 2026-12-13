
from datetime import datetime, timezone

from fastapi import Response

from app.core.config import settings


# ==========================================
# Calculate cookie lifetime
# ==========================================

def calculate_cookie_max_age(
    expires_at: datetime,
) -> int:

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    now = datetime.now(timezone.utc)

    remaining = (
        expires_at - now
    ).total_seconds()

    return max(0, int(remaining))


# ==========================================
# Set authentication cookies
# ==========================================

def set_auth_cookies(
    response: Response,
    *,
    session_token: str,
    csrf_token: str,
    expires_at: datetime,
) -> None:

    max_age = calculate_cookie_max_age(
        expires_at
    )

    if max_age <= 0:
        raise ValueError(
            "Cannot set cookies for an expired session."
        )

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_token,
        max_age=max_age,
        path=settings.COOKIE_PATH,
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
    )

    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age,
        path=settings.COOKIE_PATH,
        secure=settings.COOKIE_SECURE,
        httponly=False,
        samesite=settings.COOKIE_SAMESITE,
    )


# ==========================================
# Clear authentication cookies
# ==========================================

def clear_auth_cookies(
    response: Response,
) -> None:

    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path=settings.COOKIE_PATH,
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
    )

    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME,
        path=settings.COOKIE_PATH,
        secure=settings.COOKIE_SECURE,
        httponly=False,
        samesite=settings.COOKIE_SAMESITE,
    )
