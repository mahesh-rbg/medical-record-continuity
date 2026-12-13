
from datetime import timedelta

import pytest

from app.database.mixins import utc_now

from app.models import PatientAccessGrant

from app.services.session_service import (
    create_session,
    lock_session,
)

from app.services.patient_access_service import (
    PatientAccessError,
    lock_doctor_session,
    create_access_grant,
    get_locked_access_grant,
)

from app.services.revocation_service import (
    revoke_patient_grant,
    terminate_session,
)

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)


@pytest.fixture
def context(db_session):

    patient = create_patient(
        db_session,
        number=501,
    )

    doctor = create_doctor(
        db_session,
        number=501,
    )

    hospital = create_hospital(
        db_session,
        number=501,
    )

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
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
        "session": credentials.session,
    }


def build_grant(db, context):

    return create_access_grant(
        db,
        session=context["session"],
        patient=context["patient"],
        hospital_id=context["hospital"].id,
        access_reason="Fictional consultation",
        verification_method="dob",
        verified_dob=context["patient"].date_of_birth,
    )


def test_lock_session_returns_same_identity(
    db_session,
    context,
):

    session = context["session"]

    locked = lock_session(
        db_session,
        session,
    )

    assert locked.id == session.id
    assert locked.doctor_id == session.doctor_id


def test_active_doctor_session_can_be_locked(
    db_session,
    context,
):

    locked = lock_doctor_session(
        db_session,
        context["session"],
    )

    assert locked.revoked_at is None
    assert locked.role == "doctor"


def test_revoked_session_cannot_create_grant(
    db_session,
    context,
):

    terminate_session(
        db_session,
        session=context["session"],
    )

    with pytest.raises(PatientAccessError):
        build_grant(db_session, context)


def test_expired_session_cannot_create_grant(
    db_session,
    context,
):

    session = context["session"]

    session.created_at = (
        utc_now() - timedelta(hours=10)
    )

    session.expires_at = (
        utc_now() - timedelta(hours=1)
    )

    session.last_activity_at = session.created_at

    db_session.flush()

    with pytest.raises(PatientAccessError):
        build_grant(db_session, context)


def test_locked_grant_is_available(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is not None
    assert locked.id == grant.id
    assert locked.patient_id == context["patient"].id


def test_locked_grant_rejects_revocation(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    revoke_patient_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is None


def test_locked_grant_rejects_expiration(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    grant.created_at = (
        utc_now() - timedelta(minutes=40)
    )

    grant.expires_at = (
        utc_now() - timedelta(minutes=10)
    )

    db_session.flush()

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is None


def test_locked_grant_rejects_different_session(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    other_session = create_session(
        db_session,
        role="doctor",
        doctor_id=context["doctor"].id,
    ).session

    locked = get_locked_access_grant(
        db_session,
        session=other_session,
        grant_id=grant.id,
    )

    assert locked is None


def test_locked_grant_rejects_revoked_session(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    terminate_session(
        db_session,
        session=context["session"],
    )

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is None


def test_session_termination_revokes_all_grants(
    db_session,
    context,
):

    first = build_grant(
        db_session,
        context,
    )

    second_patient = create_patient(
        db_session,
        number=502,
    )

    second_context = {
        **context,
        "patient": second_patient,
    }

    second = build_grant(
        db_session,
        second_context,
    )

    revoked = terminate_session(
        db_session,
        session=context["session"],
    )

    assert context["session"].revoked_at is not None

    assert {item.id for item in revoked} == {
        first.id,
        second.id,
    }

    for grant_id in (first.id, second.id):

        grant = db_session.get(
            PatientAccessGrant,
            grant_id,
        )

        assert grant.revoked_at is not None
        assert grant.revocation_reason == "User logout"


def test_locked_grant_rejects_inactive_patient(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    context["patient"].is_active = False

    db_session.flush()

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is None


def test_locked_grant_rejects_unverified_doctor(
    db_session,
    context,
):

    grant = build_grant(
        db_session,
        context,
    )

    context["doctor"].is_verified = False

    db_session.flush()

    locked = get_locked_access_grant(
        db_session,
        session=context["session"],
        grant_id=grant.id,
    )

    assert locked is None
