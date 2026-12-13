
from datetime import timedelta
from uuid import UUID

import pytest

from sqlalchemy import select

from app.database.mixins import utc_now

from app.models.audit_log import AuditLog

from app.models.patient_access_grant import (
    PatientAccessGrant,
)

from app.services.audit_service import (
    AuditAction,
    AuditServiceError,
    create_audit_log,
    generate_request_id,
    validate_event_metadata,
    normalize_ip_address,
)

from app.services.session_service import (
    create_session,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


# ==========================================
# Shared fixtures
# ==========================================

@pytest.fixture
def patient(db_session):

    return create_patient(db_session)


@pytest.fixture
def doctor_context(db_session):

    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=doctor.id,
    )

    return {
        "doctor": doctor,
        "hospital": hospital,
        "session": credentials.session,
    }


@pytest.fixture
def access_context(
    db_session,
    patient,
    doctor_context,
):

    now = utc_now()

    grant = PatientAccessGrant(
        patient_id=patient.id,
        doctor_id=doctor_context["doctor"].id,
        hospital_id=doctor_context["hospital"].id,
        session_id=doctor_context["session"].id,
        verification_method="dob",
        access_reason="Fictional consultation",
        created_at=now,
        expires_at=now + timedelta(minutes=30),
    )

    db_session.add(grant)
    db_session.flush()

    return {
        **doctor_context,
        "patient": patient,
        "grant": grant,
    }


def anonymous_event(db, **overrides):

    values = {
        "actor_type": "anonymous",
        "action": AuditAction.PATIENT_LOGIN,
        "outcome": "failure",
    }

    values.update(overrides)

    return create_audit_log(db, **values)


def grant_event(db, context, **overrides):

    values = {
        "actor_type": "doctor",
        "actor_doctor_id": context["doctor"].id,
        "target_patient_id": context["patient"].id,
        "hospital_id": context["hospital"].id,
        "session_id": context["session"].id,
        "access_grant_id": context["grant"].id,
        "action": AuditAction.PATIENT_ACCESS_GRANTED,
        "outcome": "success",
    }

    values.update(overrides)

    return create_audit_log(db, **values)


# ==========================================
# Audit creation tests (8)
# ==========================================

def test_create_patient_audit(
    db_session,
    patient,
):

    log = create_audit_log(
        db_session,
        actor_type="patient",
        actor_patient_id=patient.id,
        target_patient_id=patient.id,
        action=AuditAction.PATIENT_LOGIN,
        outcome="success",
    )

    assert log.id is not None
    assert log.actor_patient_id == patient.id


def test_create_doctor_audit(
    db_session,
    doctor_context,
):

    log = create_audit_log(
        db_session,
        actor_type="doctor",
        actor_doctor_id=doctor_context["doctor"].id,
        action=AuditAction.DOCTOR_LOGIN,
        outcome="success",
    )

    assert log.actor_type == "doctor"
    assert log.actor_patient_id is None


def test_create_system_audit(db_session):

    log = create_audit_log(
        db_session,
        actor_type="system",
        action=AuditAction.SESSION_REVOKED,
        outcome="success",
    )

    assert log.actor_type == "system"


def test_create_anonymous_audit(db_session):

    log = anonymous_event(db_session)

    assert log.actor_type == "anonymous"
    assert log.outcome == "failure"


def test_audit_is_stored_in_database(db_session):

    log = anonymous_event(db_session)

    log_id = log.id

    db_session.expunge(log)

    stored = db_session.scalar(
        select(AuditLog).where(
            AuditLog.id == log_id
        )
    )

    assert stored is not None
    assert stored.action == "patient_login"


def test_audit_timestamp(db_session):

    before = utc_now()

    log = anonymous_event(db_session)

    assert before <= log.created_at <= utc_now()


def test_audit_description_generated(db_session):

    log = anonymous_event(db_session)

    assert log.description == (
        "Patient login: failure."
    )


def test_audit_resource_reference(
    db_session,
    patient,
):

    log = create_audit_log(
        db_session,
        actor_type="patient",
        actor_patient_id=patient.id,
        target_patient_id=patient.id,
        action=AuditAction.PATIENT_LOGIN,
        outcome="success",
        resource_type="patient",
        resource_id=patient.id,
    )

    assert log.resource_type == "patient"
    assert log.resource_id == patient.id


# ==========================================
# Actor and event validation tests (8)
# ==========================================

def test_missing_patient_actor_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            actor_type="patient",
        )


def test_missing_doctor_actor_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            actor_type="doctor",
        )


def test_mixed_actor_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            actor_type="patient",
            actor_patient_id=1,
            actor_doctor_id=1,
        )


def test_anonymous_identity_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            actor_patient_id=1,
        )


def test_invalid_actor_type_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            actor_type="administrator",
        )


def test_invalid_outcome_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            outcome="unknown",
        )


def test_invalid_action_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            action="unsupported_action",
        )


def test_invalid_identifier_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            target_patient_id=-1,
        )


# ==========================================
# Metadata security tests (10)
# ==========================================

def test_allowed_metadata():

    metadata = {
        "purpose": "patient_login",
        "attempt_count": 2,
        "simulation": True,
    }

    assert validate_event_metadata(
        metadata
    ) == metadata


@pytest.mark.parametrize(
    "field",
    [
        "otp",
        "password",
        "session_token",
        "csrf_token",
        "dummy_aadhaar",
        "date_of_birth",
    ],
)
def test_sensitive_metadata_rejected(field):

    with pytest.raises(AuditServiceError):

        validate_event_metadata({
            field: "fictional-secret"
        })


def test_unapproved_metadata_value_rejected():

    with pytest.raises(AuditServiceError):

        validate_event_metadata({
            "reason_code": "123456"
        })


def test_nested_metadata_rejected():

    with pytest.raises(AuditServiceError):

        validate_event_metadata({
            "purpose": {
                "otp": "123456"
            }
        })


def test_invalid_attempt_count_rejected():

    with pytest.raises(AuditServiceError):

        validate_event_metadata({
            "attempt_count": 6
        })


# ==========================================
# Request and resource tests (6)
# ==========================================

def test_generate_request_id():

    request_id = generate_request_id()

    assert len(request_id) == 36
    assert UUID(request_id).version == 4


def test_invalid_request_id_rejected(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            request_id="invalid-request",
        )


def test_ipv4_address():

    assert normalize_ip_address(
        "127.0.0.1"
    ) == "127.0.0.1"


def test_ipv6_address():

    assert normalize_ip_address(
        "::1"
    ) == "::1"


def test_invalid_ip_address():

    with pytest.raises(AuditServiceError):

        normalize_ip_address(
            "999.999.999.999"
        )


def test_resource_id_requires_type(db_session):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            resource_id=1,
        )


# ==========================================
# Session and grant context tests (8)
# ==========================================

def test_valid_patient_session_context(
    db_session,
    patient,
):

    credentials = create_session(
        db_session,
        role="patient",
        patient_id=patient.id,
    )

    log = create_audit_log(
        db_session,
        actor_type="patient",
        actor_patient_id=patient.id,
        session_id=credentials.session.id,
        action=AuditAction.SESSION_CREATED,
        outcome="success",
    )

    assert log.session_id == credentials.session.id


def test_mismatched_patient_session_rejected(
    db_session,
    patient,
):

    second = create_patient(
        db_session,
        number=2,
    )

    credentials = create_session(
        db_session,
        role="patient",
        patient_id=patient.id,
    )

    with pytest.raises(AuditServiceError):

        create_audit_log(
            db_session,
            actor_type="patient",
            actor_patient_id=second.id,
            session_id=credentials.session.id,
            action=AuditAction.SESSION_CREATED,
            outcome="success",
        )


def test_valid_doctor_session_context(
    db_session,
    doctor_context,
):

    log = create_audit_log(
        db_session,
        actor_type="doctor",
        actor_doctor_id=doctor_context["doctor"].id,
        session_id=doctor_context["session"].id,
        action=AuditAction.SESSION_CREATED,
        outcome="success",
    )

    assert log.session_id is not None


def test_anonymous_session_rejected(
    db_session,
    doctor_context,
):

    with pytest.raises(AuditServiceError):

        anonymous_event(
            db_session,
            session_id=doctor_context["session"].id,
        )


def test_valid_access_grant_context(
    db_session,
    access_context,
):

    log = grant_event(
        db_session,
        access_context,
    )

    assert log.access_grant_id == (
        access_context["grant"].id
    )


def test_grant_patient_mismatch_rejected(
    db_session,
    access_context,
):

    second = create_patient(
        db_session,
        number=2,
    )

    with pytest.raises(AuditServiceError):

        grant_event(
            db_session,
            access_context,
            target_patient_id=second.id,
        )


def test_grant_hospital_mismatch_rejected(
    db_session,
    access_context,
):

    second = create_hospital(
        db_session,
        number=2,
    )

    with pytest.raises(AuditServiceError):

        grant_event(
            db_session,
            access_context,
            hospital_id=second.id,
        )


def test_grant_session_mismatch_rejected(
    db_session,
    access_context,
):

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=access_context["doctor"].id,
    )

    with pytest.raises(AuditServiceError):

        grant_event(
            db_session,
            access_context,
            session_id=credentials.session.id,
        )
