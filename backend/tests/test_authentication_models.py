from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session as DBSession

from app.models.session import Session
from app.models.otp_verification import OTPVerification
from app.models.patient_access_grant import PatientAccessGrant

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


# ==================================================
# TEST DATA HELPERS
# ==================================================


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(
        tzinfo=None,
        microsecond=0,
    )


def fake_hash() -> str:
    return sha256(uuid4().bytes).hexdigest()


def save(db, instance):
    db.add(instance)
    db.flush()
    return instance


def assert_rejected(
    db: DBSession,
    instance,
    error_code: int,
    constraint_name: str,
) -> None:
    db.add(instance)

    try:
        with pytest.raises(
            (IntegrityError, OperationalError)
        ) as error:
            db.flush()

        assert error.value.orig.args[0] == error_code
        assert constraint_name in str(error.value.orig)

    finally:
        db.rollback()

def build_session(**overrides) -> Session:
    now = utc_now()

    values = {
        "token_hash": fake_hash(),
        "csrf_token_hash": fake_hash(),
        "role": "patient",
        "patient_id": None,
        "doctor_id": None,
        "created_at": now,
        "expires_at": now + timedelta(hours=24),
        "last_activity_at": now,
        "ip_address": "127.0.0.1",
        "user_agent": "Pytest",
    }

    values.update(overrides)

    return Session(**values)


def build_otp(**overrides) -> OTPVerification:
    now = utc_now()

    values = {
        "challenge_id": uuid4().hex,
        "otp_hash": fake_hash(),
        "purpose": "patient_login",
        "patient_id": None,
        "doctor_id": None,
        "session_id": None,
        "hospital_id": None,
        "access_reason": None,
        "attempt_count": 0,
        "max_attempts": 5,
        "created_at": now,
        "expires_at": now + timedelta(minutes=5),
    }

    values.update(overrides)

    return OTPVerification(**values)


def build_grant(context, **overrides) -> PatientAccessGrant:
    now = utc_now()

    values = {
        "patient_id": context["patient"].id,
        "doctor_id": context["doctor"].id,
        "hospital_id": context["hospital"].id,
        "session_id": context["session"].id,
        "verification_method": "dob",
        "otp_verification_id": None,
        "access_reason": "Fictional consultation",
        "created_at": now,
        "expires_at": now + timedelta(minutes=30),
    }

    values.update(overrides)

    return PatientAccessGrant(**values)


@pytest.fixture
def access_context(db_session: DBSession):
    patient = create_patient(db_session)
    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    create_affiliation(db_session, doctor, hospital)

    doctor_session = save(
        db_session,
        build_session(
            role="doctor",
            doctor_id=doctor.id,
            expires_at=utc_now() + timedelta(hours=8),
        ),
    )

    return {
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
        "session": doctor_session,
    }


def create_access_otp(db, context):
    now = utc_now()

    return save(
        db,
        build_otp(
            purpose="patient_access",
            patient_id=context["patient"].id,
            doctor_id=context["doctor"].id,
            session_id=context["session"].id,
            hospital_id=context["hospital"].id,
            access_reason="Fictional consultation",
            verified_at=now,
            consumed_at=now,
        ),
    )


# ==================================================
# SESSION TESTS — 8 TESTS
# ==================================================


def test_create_patient_session(db_session):
    patient = create_patient(db_session)

    session = save(
        db_session,
        build_session(patient_id=patient.id),
    )

    assert session.id is not None
    assert session.role == "patient"
    assert session.patient_id == patient.id
    assert session.doctor_id is None
    assert len(session.token_hash) == 64


def test_create_doctor_session(db_session):
    doctor = create_doctor(db_session)

    session = save(
        db_session,
        build_session(
            role="doctor",
            doctor_id=doctor.id,
            expires_at=utc_now() + timedelta(hours=8),
        ),
    )

    assert session.id is not None
    assert session.role == "doctor"
    assert session.doctor_id == doctor.id
    assert session.patient_id is None


def test_duplicate_session_token(db_session):
    patient = create_patient(db_session)

    first = save(
        db_session,
        build_session(patient_id=patient.id),
    )

    second = build_session(
        patient_id=patient.id,
        token_hash=first.token_hash,
    )

    assert_rejected(
        db_session,
        second,
        1062,
        "uq_sessions_token_hash",
    )


def test_session_without_owner(db_session):
    session = build_session()

    assert_rejected(
        db_session,
        session,
        3819,
        "ck_sessions_valid_session_owner",
    )


def test_session_with_both_owners(db_session):
    patient = create_patient(db_session)
    doctor = create_doctor(db_session)

    session = build_session(
        patient_id=patient.id,
        doctor_id=doctor.id,
    )

    assert_rejected(
        db_session,
        session,
        3819,
        "ck_sessions_valid_session_owner",
    )


def test_invalid_session_role(db_session):
    patient = create_patient(db_session)

    session = build_session(
        role="admin",
        patient_id=patient.id,
    )

    assert_rejected(
        db_session,
        session,
        3819,
        "ck_sessions_valid_session_owner",
    )


def test_invalid_session_expiry(db_session):
    patient = create_patient(db_session)
    now = utc_now()

    session = build_session(
        patient_id=patient.id,
        created_at=now,
        expires_at=now - timedelta(minutes=1),
    )

    assert_rejected(
        db_session,
        session,
        3819,
        "ck_sessions_valid_session_expiry",
    )


def test_revoke_session(db_session):
    patient = create_patient(db_session)

    session = save(
        db_session,
        build_session(patient_id=patient.id),
    )

    session.revoked_at = utc_now()

    db_session.flush()
    db_session.refresh(session)

    assert session.revoked_at is not None


# ==================================================
# OTP VERIFICATION TESTS — 9 TESTS
# ==================================================


def test_create_patient_login_otp(db_session):
    patient = create_patient(db_session)

    otp = save(
        db_session,
        build_otp(patient_id=patient.id),
    )

    assert otp.id is not None
    assert otp.purpose == "patient_login"
    assert otp.attempt_count == 0
    assert otp.max_attempts == 5
    assert otp.verified_at is None


def test_create_doctor_login_otp(db_session):
    doctor = create_doctor(db_session)

    otp = save(
        db_session,
        build_otp(
            purpose="doctor_login",
            doctor_id=doctor.id,
        ),
    )

    assert otp.id is not None
    assert otp.doctor_id == doctor.id
    assert otp.patient_id is None


def test_create_patient_access_otp(
    db_session,
    access_context,
):
    otp = create_access_otp(
        db_session,
        access_context,
    )

    assert otp.id is not None
    assert otp.purpose == "patient_access"
    assert otp.session_id == access_context["session"].id
    assert otp.patient_id == access_context["patient"].id
    assert otp.doctor_id == access_context["doctor"].id
    assert otp.hospital_id == access_context["hospital"].id
    assert otp.access_reason == "Fictional consultation"

def test_duplicate_otp_challenge(db_session):
    patient = create_patient(db_session)

    first = save(
        db_session,
        build_otp(patient_id=patient.id),
    )

    second = build_otp(
        patient_id=patient.id,
        challenge_id=first.challenge_id,
    )

    assert_rejected(
        db_session,
        second,
        1062,
        "uq_otp_verifications_challenge_id",
    )


def test_invalid_otp_owner(db_session):
    otp = build_otp()

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_owner",
    )


def test_negative_otp_attempts(db_session):
    patient = create_patient(db_session)

    otp = build_otp(
        patient_id=patient.id,
        attempt_count=-1,
    )

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_attempts",
    )


def test_otp_attempt_limit(db_session):
    patient = create_patient(db_session)

    otp = build_otp(
        patient_id=patient.id,
        attempt_count=6,
        max_attempts=5,
    )

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_attempts",
    )


def test_invalid_otp_expiry(db_session):
    patient = create_patient(db_session)
    now = utc_now()

    otp = build_otp(
        patient_id=patient.id,
        created_at=now,
        expires_at=now - timedelta(minutes=1),
    )

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_expiry",
    )


def test_record_otp_verification_and_consumption(
    db_session,
):
    patient = create_patient(db_session)

    otp = save(
        db_session,
        build_otp(patient_id=patient.id),
    )

    otp.attempt_count = 1
    otp.verified_at = utc_now()
    otp.consumed_at = utc_now()

    db_session.flush()
    db_session.refresh(otp)

    assert otp.attempt_count == 1
    assert otp.verified_at is not None
    assert otp.consumed_at is not None


# ==================================================
# PATIENT ACCESS GRANT TESTS — 8 TESTS
# ==================================================


def test_create_dob_access_grant(
    db_session,
    access_context,
):
    grant = save(
        db_session,
        build_grant(access_context),
    )

    assert grant.id is not None
    assert grant.verification_method == "dob"
    assert grant.otp_verification_id is None
    assert grant.patient_id == access_context["patient"].id


def test_create_otp_access_grant(
    db_session,
    access_context,
):
    otp = create_access_otp(
        db_session,
        access_context,
    )

    grant = save(
        db_session,
        build_grant(
            access_context,
            verification_method="otp",
            otp_verification_id=otp.id,
        ),
    )

    assert grant.id is not None
    assert grant.verification_method == "otp"
    assert grant.otp_verification_id == otp.id


def test_otp_grant_without_otp_reference(
    db_session,
    access_context,
):
    grant = build_grant(
        access_context,
        verification_method="otp",
        otp_verification_id=None,
    )

    assert_rejected(
        db_session,
        grant,
        3819,
        "ck_patient_access_grants_valid_verification_reference",
    )


def test_dob_grant_with_otp_reference(
    db_session,
    access_context,
):
    otp = create_access_otp(
        db_session,
        access_context,
    )

    grant = build_grant(
        access_context,
        verification_method="dob",
        otp_verification_id=otp.id,
    )

    assert_rejected(
        db_session,
        grant,
        3819,
        "ck_patient_access_grants_valid_verification_reference",
    )


def test_invalid_grant_verification_method(
    db_session,
    access_context,
):
    grant = build_grant(
        access_context,
        verification_method="password",
    )

    db_session.add(grant)

    try:
        with pytest.raises(
            (IntegrityError, OperationalError)
        ) as error:
            db_session.flush()

        assert error.value.orig.args[0] == 3819

        message = str(error.value.orig)

        assert (
            "ck_patient_access_grants_valid_verification_method"
            in message
            or
            "ck_patient_access_grants_valid_verification_reference"
            in message
        )

    finally:
        db_session.rollback()


def test_invalid_grant_expiry(
    db_session,
    access_context,
):
    now = utc_now()

    grant = build_grant(
        access_context,
        created_at=now,
        expires_at=now - timedelta(minutes=1),
    )

    assert_rejected(
        db_session,
        grant,
        3819,
        "ck_patient_access_grants_valid_grant_expiry",
    )


def test_duplicate_otp_access_grant(
    db_session,
    access_context,
):
    otp = create_access_otp(
        db_session,
        access_context,
    )

    save(
        db_session,
        build_grant(
            access_context,
            verification_method="otp",
            otp_verification_id=otp.id,
        ),
    )

    duplicate = build_grant(
        access_context,
        verification_method="otp",
        otp_verification_id=otp.id,
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_patient_access_grants_otp_verification_id",
    )


def test_revoke_patient_access_grant(
    db_session,
    access_context,
):
    grant = save(
        db_session,
        build_grant(access_context),
    )

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Consultation completed"

    db_session.flush()
    db_session.refresh(grant)

    assert grant.revoked_at is not None
    assert grant.revocation_reason == "Consultation completed"


# ==================================================
# PATIENT ACCESS OTP CONTEXT TESTS
# ==================================================


@pytest.mark.parametrize(
    "overrides",
    [
        {"hospital_id": None},
        {"access_reason": None},
        {"access_reason": ""},
        {"access_reason": "abc"},
        {"access_reason": "     "},
    ],
)
def test_patient_access_otp_requires_context(
    db_session,
    access_context,
    overrides,
):
    values = {
        "purpose": "patient_access",
        "patient_id": access_context["patient"].id,
        "doctor_id": access_context["doctor"].id,
        "session_id": access_context["session"].id,
        "hospital_id": access_context["hospital"].id,
        "access_reason": "Fictional consultation",
    }

    values.update(overrides)

    otp = build_otp(**values)

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_owner",
    )


@pytest.mark.parametrize(
    "purpose",
    ["patient_login", "doctor_login"],
)
@pytest.mark.parametrize(
    "context_field",
    ["hospital_id", "access_reason"],
)
def test_login_otp_rejects_access_context(
    db_session,
    access_context,
    purpose,
    context_field,
):
    values = {
        "purpose": purpose,
        "patient_id": None,
        "doctor_id": None,
    }

    if purpose == "patient_login":
        values["patient_id"] = access_context["patient"].id

    else:
        values["doctor_id"] = access_context["doctor"].id

    if context_field == "hospital_id":
        values["hospital_id"] = access_context["hospital"].id

    else:
        values["access_reason"] = "Fictional consultation"

    otp = build_otp(**values)

    assert_rejected(
        db_session,
        otp,
        3819,
        "ck_otp_verifications_valid_otp_owner",
    )


@pytest.mark.parametrize("length", [256, 500])
def test_patient_access_otp_long_reason(
    db_session,
    access_context,
    length,
):
    reason = "A" * length

    otp = save(
        db_session,
        build_otp(
            purpose="patient_access",
            patient_id=access_context["patient"].id,
            doctor_id=access_context["doctor"].id,
            session_id=access_context["session"].id,
            hospital_id=access_context["hospital"].id,
            access_reason=reason,
        ),
    )

    db_session.refresh(otp)

    assert otp.access_reason == reason
    assert len(otp.access_reason) == length


@pytest.mark.parametrize("length", [256, 500])
def test_patient_access_grant_long_reason(
    db_session,
    access_context,
    length,
):
    reason = "A" * length

    grant = save(
        db_session,
        build_grant(
            access_context,
            access_reason=reason,
        ),
    )

    db_session.refresh(grant)

    assert grant.access_reason == reason
    assert len(grant.access_reason) == length
