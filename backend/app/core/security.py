
import hashlib
import hmac
import json
import secrets

from typing import Literal
from uuid import uuid4

from app.core.config import settings


OTPPurpose = Literal[
    "patient_login",
    "doctor_login",
    "patient_access",
]


# ==========================================
# OTP generation
# ==========================================

def generate_otp() -> str:
    """
    Generate a cryptographically secure numeric OTP.

    Leading zeroes are preserved.
    """

    upper_limit = 10 ** settings.OTP_LENGTH

    number = secrets.randbelow(upper_limit)

    return str(number).zfill(settings.OTP_LENGTH)


def generate_challenge_id() -> str:
    """
    Generate a unique identifier for an OTP challenge.
    """

    return uuid4().hex


def is_valid_otp_format(otp: str) -> bool:
    """
    Validate OTP length and ASCII numeric format.
    """

    return (
        isinstance(otp, str)
        and len(otp) == settings.OTP_LENGTH
        and otp.isascii()
        and otp.isdigit()
    )


# ==========================================
# OTP hashing and verification
# ==========================================

def hash_otp(
    otp: str,
    challenge_id: str,
    purpose: OTPPurpose,
) -> str:
    """
    Hash an OTP using HMAC-SHA256.

    Bind the OTP to its challenge and purpose.
    """

    if not is_valid_otp_format(otp):
        raise ValueError("Invalid OTP format.")

    if not challenge_id:
        raise ValueError("Challenge ID is required.")

    if purpose not in (
        "patient_login",
        "doctor_login",
        "patient_access",
    ):
        raise ValueError("Invalid OTP purpose.")

    secret_key = bytes.fromhex(
        settings.OTP_SECRET_KEY.get_secret_value()
    )

    payload = json.dumps(
        [
            "mrc-otp-v1",
            challenge_id,
            purpose,
            otp,
        ],
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")

    return hmac.new(
        key=secret_key,
        msg=payload,
        digestmod=hashlib.sha256,
    ).hexdigest()


def verify_otp(
    otp: str,
    challenge_id: str,
    purpose: OTPPurpose,
    expected_hash: str,
) -> bool:
    """
    Verify an OTP using constant-time hash comparison.

    Expiration and attempt limits are enforced
    separately by the OTP service.
    """

    if not is_valid_otp_format(otp):
        return False

    if not is_valid_sha256_hash(expected_hash):
        return False

    try:
        calculated_hash = hash_otp(
            otp=otp,
            challenge_id=challenge_id,
            purpose=purpose,
        )
    except ValueError:
        return False

    return hmac.compare_digest(
        calculated_hash,
        expected_hash,
    )


# ==========================================
# Session token generation
# ==========================================

def generate_session_token() -> str:
    """
    Generate a cryptographically secure opaque
    session token.
    """

    return secrets.token_urlsafe(
        settings.SESSION_TOKEN_BYTES
    )


# ==========================================
# CSRF token generation
# ==========================================

def generate_csrf_token() -> str:
    """
    Generate a cryptographically secure CSRF token.
    """

    return secrets.token_urlsafe(
        settings.CSRF_TOKEN_BYTES
    )


# ==========================================
# Hash validation
# ==========================================

def is_valid_sha256_hash(value: str) -> bool:
    """
    Validate a lowercase SHA-256 hexadecimal digest.
    """

    return (
        isinstance(value, str)
        and len(value) == 64
        and all(
            character in "0123456789abcdef"
            for character in value
        )
    )


# ==========================================
# Token hashing and verification
# ==========================================

def hash_token(token: str) -> str:
    """
    Generate a SHA-256 hash of a security token.
    """

    if not isinstance(token, str) or not token:
        raise ValueError("Token must be a non-empty string.")

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def verify_token(
    token: str,
    expected_hash: str,
) -> bool:
    """
    Verify a token against its stored SHA-256 hash.
    """

    if not isinstance(token, str) or not token:
        return False

    if not is_valid_sha256_hash(expected_hash):
        return False

    calculated_hash = hash_token(token)

    return hmac.compare_digest(
        calculated_hash,
        expected_hash,
    )
