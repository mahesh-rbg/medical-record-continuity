
import hashlib
import re

from uuid import UUID

import pytest

from app.core.config import settings

from app.core.security import (
    generate_otp,
    generate_challenge_id,
    is_valid_otp_format,
    hash_otp,
    verify_otp,
    generate_session_token,
    generate_csrf_token,
    is_valid_sha256_hash,
    hash_token,
    verify_token,
)


# ==========================================
# OTP generation tests (5)
# ==========================================

def test_generate_otp_length():
    otp = generate_otp()

    assert len(otp) == settings.OTP_LENGTH


def test_generate_otp_numeric():
    otp = generate_otp()

    assert otp.isascii()
    assert otp.isdigit()


def test_generate_otp_preserves_leading_zeroes(monkeypatch):
    monkeypatch.setattr(
        "app.core.security.secrets.randbelow",
        lambda upper_limit: 1,
    )

    assert generate_otp() == str(1).zfill(
        settings.OTP_LENGTH
    )


def test_generate_otp_valid_range():
    for _ in range(100):
        otp = generate_otp()

        assert 0 <= int(otp) < 10 ** settings.OTP_LENGTH


def test_validate_otp_format():
    assert is_valid_otp_format(
        "1" * settings.OTP_LENGTH
    )

    assert not is_valid_otp_format("")
    assert not is_valid_otp_format("123")
    assert not is_valid_otp_format("abcdef")
    assert not is_valid_otp_format(
        "１" * settings.OTP_LENGTH
    )


# ==========================================
# Challenge identifier tests (3)
# ==========================================

def test_challenge_id_length():
    assert len(generate_challenge_id()) == 32


def test_challenge_id_uuid_format():
    challenge_id = generate_challenge_id()

    assert UUID(hex=challenge_id).version == 4


def test_challenge_ids_are_distinct():
    identifiers = {
        generate_challenge_id()
        for _ in range(100)
    }

    assert len(identifiers) == 100


# ==========================================
# OTP hashing tests (7)
# ==========================================

def test_otp_hash_length():
    digest = hash_otp(
        generate_otp(),
        generate_challenge_id(),
        "patient_login",
    )

    assert len(digest) == 64


def test_otp_hash_hexadecimal_format():
    digest = hash_otp(
        generate_otp(),
        generate_challenge_id(),
        "patient_login",
    )

    assert is_valid_sha256_hash(digest)


def test_otp_hash_is_deterministic():
    otp = generate_otp()
    challenge_id = generate_challenge_id()

    first = hash_otp(
        otp, challenge_id, "patient_login"
    )

    second = hash_otp(
        otp, challenge_id, "patient_login"
    )

    assert first == second


def test_otp_hash_changes_with_challenge():
    otp = generate_otp()

    first = hash_otp(
        otp,
        generate_challenge_id(),
        "patient_login",
    )

    second = hash_otp(
        otp,
        generate_challenge_id(),
        "patient_login",
    )

    assert first != second


def test_otp_hash_changes_with_purpose():
    otp = generate_otp()
    challenge_id = generate_challenge_id()

    patient_hash = hash_otp(
        otp, challenge_id, "patient_login"
    )

    doctor_hash = hash_otp(
        otp, challenge_id, "doctor_login"
    )

    access_hash = hash_otp(
        otp, challenge_id, "patient_access"
    )

    assert len({
        patient_hash,
        doctor_hash,
        access_hash,
    }) == 3


def test_otp_hash_is_not_plain_sha256():
    otp = generate_otp()

    digest = hash_otp(
        otp,
        generate_challenge_id(),
        "patient_login",
    )

    plain_hash = hashlib.sha256(
        otp.encode("utf-8")
    ).hexdigest()

    assert digest != plain_hash


def test_hash_otp_rejects_invalid_format():
    with pytest.raises(
        ValueError,
        match="Invalid OTP format",
    ):
        hash_otp(
            "invalid",
            generate_challenge_id(),
            "patient_login",
        )


# ==========================================
# OTP verification tests (5)
# ==========================================

def test_verify_correct_otp():
    otp = generate_otp()
    challenge_id = generate_challenge_id()

    digest = hash_otp(
        otp, challenge_id, "patient_login"
    )

    assert verify_otp(
        otp,
        challenge_id,
        "patient_login",
        digest,
    )


def test_verify_incorrect_otp():
    otp = "1" * settings.OTP_LENGTH
    wrong_otp = "2" * settings.OTP_LENGTH

    challenge_id = generate_challenge_id()

    digest = hash_otp(
        otp, challenge_id, "patient_login"
    )

    assert not verify_otp(
        wrong_otp,
        challenge_id,
        "patient_login",
        digest,
    )


def test_verify_otp_wrong_challenge():
    otp = generate_otp()

    digest = hash_otp(
        otp,
        generate_challenge_id(),
        "patient_login",
    )

    assert not verify_otp(
        otp,
        generate_challenge_id(),
        "patient_login",
        digest,
    )


def test_verify_otp_wrong_purpose():
    otp = generate_otp()
    challenge_id = generate_challenge_id()

    digest = hash_otp(
        otp, challenge_id, "patient_login"
    )

    assert not verify_otp(
        otp,
        challenge_id,
        "doctor_login",
        digest,
    )


def test_verify_otp_invalid_hash():
    assert not verify_otp(
        generate_otp(),
        generate_challenge_id(),
        "patient_login",
        "invalid-hash",
    )


# ==========================================
# Session token tests (4)
# ==========================================

def test_session_token_generation():
    token = generate_session_token()

    assert isinstance(token, str)
    assert len(token) >= 43


def test_session_token_url_safe():
    token = generate_session_token()

    assert re.fullmatch(
        r"[A-Za-z0-9_-]+",
        token,
    )


def test_session_tokens_are_distinct():
    tokens = {
        generate_session_token()
        for _ in range(100)
    }

    assert len(tokens) == 100


def test_session_token_hashing():
    token = generate_session_token()

    digest = hash_token(token)

    assert len(digest) == 64
    assert is_valid_sha256_hash(digest)
    assert digest != token


# ==========================================
# CSRF token tests (3)
# ==========================================

def test_csrf_token_generation():
    token = generate_csrf_token()

    assert isinstance(token, str)
    assert len(token) >= 43


def test_csrf_tokens_are_distinct():
    tokens = {
        generate_csrf_token()
        for _ in range(100)
    }

    assert len(tokens) == 100


def test_csrf_token_hash_verification():
    token = generate_csrf_token()
    digest = hash_token(token)

    assert verify_token(token, digest)

    assert not verify_token(
        "incorrect-csrf-token",
        digest,
    )


# ==========================================
# General token verification tests (3)
# ==========================================

def test_verify_correct_token():
    token = generate_session_token()

    assert verify_token(
        token,
        hash_token(token),
    )


def test_verify_incorrect_token():
    token = generate_session_token()

    assert not verify_token(
        "incorrect-token",
        hash_token(token),
    )


def test_invalid_token_and_hash_handling():
    with pytest.raises(ValueError):
        hash_token("")

    assert not verify_token("", "a" * 64)
    assert not verify_token("token", "")
    assert not verify_token("token", "invalid")

    assert not is_valid_sha256_hash("g" * 64)
    assert not is_valid_sha256_hash("a" * 63)
    assert is_valid_sha256_hash("a" * 64)
