from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError

from app.models.referral import Referral
from app.models.appointment import Appointment
from app.models.follow_up import FollowUp

from tests.test_identity_models import (
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_authentication_models import (
    utc_now,
    save,
    assert_rejected,
)

from tests.test_clinical_models import (
    clinical_context,
    clinical_visit,
    create_visit,
)


# ==================================================
# TEST DATA HELPERS
# ==================================================


@pytest.fixture
def referral_context(
    db_session,
    clinical_context,
    clinical_visit,
):
    target_doctor = create_doctor(
        db_session,
        number=2,
    )

    target_hospital = create_hospital(
        db_session,
        number=2,
    )

    create_affiliation(
        db_session,
        target_doctor,
        target_hospital,
    )

    return {
        **clinical_context,
        "source_visit": clinical_visit,
        "target_doctor": target_doctor,
        "target_hospital": target_hospital,
    }


def build_referral(context, number=1, **overrides):
    now = utc_now()

    values = {
        "referral_code": f"TESTREF{number:06d}",
        "source_visit_id": context["source_visit"].id,
        "referred_by_doctor_id": context["doctor"].id,
        "target_doctor_id": context["target_doctor"].id,
        "target_hospital_id": context["target_hospital"].id,
        "target_specialization": "Cardiology",
        "referral_reason": "Fictional specialist consultation",
        "clinical_summary": "Fictional clinical summary",
        "priority": "routine",
        "status": "pending",
        "referred_at": now,
        "recommended_by": now + timedelta(days=7),
    }

    values.update(overrides)

    return Referral(**values)


def build_follow_up(context, number=1, **overrides):
    now = utc_now()

    values = {
        "follow_up_code": f"TESTFOL{number:06d}",
        "source_visit_id": context["source_visit"].id,
        "recommended_by_doctor_id": context["doctor"].id,
        "target_doctor_id": context["doctor"].id,
        "target_hospital_id": context["hospital"].id,
        "follow_up_type": "treatment_review",
        "reason": "Fictional treatment review",
        "instructions": "Fictional follow-up instructions",
        "priority": "routine",
        "recommended_at": now,
        "due_at": now + timedelta(days=7),
        "status": "pending",
    }

    values.update(overrides)

    return FollowUp(**values)


def build_appointment(context, number=1, **overrides):
    start = utc_now() + timedelta(days=2)

    values = {
        "appointment_code": f"TESTAPT{number:06d}",
        "patient_id": context["patient"].id,
        "doctor_id": context["target_doctor"].id,
        "hospital_id": context["target_hospital"].id,
        "scheduled_by_doctor_id": context["doctor"].id,
        "appointment_type": "consultation",
        "appointment_reason": "Fictional consultation",
        "scheduled_start_at": start,
        "scheduled_end_at": start + timedelta(minutes=30),
        "status": "scheduled",
        "notes": "Fictional appointment",
    }

    values.update(overrides)

    return Appointment(**values)


@pytest.fixture
def referral_record(db_session, referral_context):
    return save(
        db_session,
        build_referral(referral_context),
    )


@pytest.fixture
def follow_up_record(db_session, referral_context):
    return save(
        db_session,
        build_follow_up(referral_context),
    )


@pytest.fixture
def appointment_record(db_session, referral_context):
    return save(
        db_session,
        build_appointment(referral_context),
    )


def accept_referral(db, referral):
    referral.status = "accepted"
    referral.accepted_at = utc_now()

    db.flush()

    return referral


def create_target_visit(db, context):
    target_context = {
        "patient": context["patient"],
        "doctor": context["target_doctor"],
        "hospital": context["target_hospital"],
    }

    now = utc_now()

    return create_visit(
        db,
        target_context,
        number=2,
        visit_date=now,
        status="completed",
        completed_at=now + timedelta(minutes=30),
    )


# ==================================================
# REFERRAL TESTS — 12 TESTS
# ==================================================


def test_create_referral(
    db_session,
    referral_context,
):
    referral = save(
        db_session,
        build_referral(referral_context),
    )

    db_session.refresh(referral)

    assert referral.id is not None
    assert referral.status == "pending"
    assert referral.priority == "routine"

    assert (
        referral.source_visit_id
        == referral_context["source_visit"].id
    )

    assert (
        referral.target_doctor_id
        == referral_context["target_doctor"].id
    )

    assert (
        referral.target_hospital_id
        == referral_context["target_hospital"].id
    )


def test_retrieve_referral(
    db_session,
    referral_record,
):
    result = db_session.execute(
        select(Referral).where(
            Referral.referral_code
            == referral_record.referral_code
        )
    ).scalar_one()

    assert result.id == referral_record.id


def test_duplicate_referral_code(
    db_session,
    referral_context,
    referral_record,
):
    duplicate = build_referral(referral_context)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_referrals_referral_code",
    )


def test_accept_referral(
    db_session,
    referral_record,
):
    accept_referral(db_session, referral_record)

    db_session.refresh(referral_record)

    assert referral_record.status == "accepted"
    assert referral_record.accepted_at is not None


def test_schedule_referral(
    db_session,
    referral_record,
):
    accept_referral(db_session, referral_record)

    referral_record.status = "scheduled"

    db_session.flush()
    db_session.refresh(referral_record)

    assert referral_record.status == "scheduled"


def test_complete_referral(
    db_session,
    referral_context,
    referral_record,
):
    accept_referral(db_session, referral_record)

    target_visit = create_target_visit(
        db_session,
        referral_context,
    )

    referral_record.status = "completed"
    referral_record.completed_at = target_visit.completed_at
    referral_record.completed_visit_id = target_visit.id
    referral_record.outcome_summary = (
        "Fictional specialist consultation completed"
    )

    db_session.flush()
    db_session.refresh(referral_record)

    assert referral_record.status == "completed"
    assert referral_record.completed_visit_id == target_visit.id

    assert (
        referral_record.source_visit_id
        != referral_record.completed_visit_id
    )

    assert (
        target_visit.patient_id
        == referral_context["patient"].id
    )


def test_decline_referral(
    db_session,
    referral_record,
):
    referral_record.status = "declined"
    referral_record.closure_reason = (
        "Fictional reason for declining"
    )

    db_session.flush()
    db_session.refresh(referral_record)

    assert referral_record.status == "declined"
    assert referral_record.closure_reason is not None


def test_cancel_referral(
    db_session,
    referral_record,
):
    referral_record.status = "cancelled"
    referral_record.closure_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(referral_record)

    assert referral_record.status == "cancelled"
    assert referral_record.closure_reason is not None


def test_referral_acceptance_without_target(
    db_session,
    referral_context,
):
    referral = build_referral(
        referral_context,
        status="accepted",
        target_doctor_id=None,
        target_hospital_id=None,
        accepted_at=utc_now(),
    )

    assert_rejected(
        db_session,
        referral,
        3819,
        "ck_referrals_valid_referral_acceptance",
    )


def test_referral_completion_without_visit(
    db_session,
    referral_context,
):
    referral = build_referral(
        referral_context,
        status="completed",
        accepted_at=utc_now(),
        completed_at=utc_now(),
        completed_visit_id=None,
    )

    assert_rejected(
        db_session,
        referral,
        3819,
        "ck_referrals_valid_referral_completion",
    )


def test_referral_completion_using_source_visit(
    db_session,
    referral_context,
):
    referral = build_referral(
        referral_context,
        status="completed",
        accepted_at=utc_now(),
        completed_at=utc_now(),
        completed_visit_id=(
            referral_context["source_visit"].id
        ),
    )

    assert_rejected(
        db_session,
        referral,
        3819,
        "ck_referrals_valid_completed_visit",
    )


def test_referral_cancellation_without_reason(
    db_session,
    referral_context,
):
    referral = build_referral(
        referral_context,
        status="cancelled",
        closure_reason=None,
    )

    assert_rejected(
        db_session,
        referral,
        3819,
        "ck_referrals_valid_referral_closure",
    )


# ==================================================
# APPOINTMENT TESTS — 14 TESTS
# ==================================================


def test_create_consultation_appointment(
    db_session,
    referral_context,
):
    appointment = save(
        db_session,
        build_appointment(referral_context),
    )

    assert appointment.id is not None
    assert appointment.status == "scheduled"
    assert appointment.appointment_type == "consultation"
    assert appointment.referral_id is None
    assert appointment.follow_up_id is None


def test_create_referral_appointment(
    db_session,
    referral_context,
    referral_record,
):
    accept_referral(db_session, referral_record)

    appointment = save(
        db_session,
        build_appointment(
            referral_context,
            appointment_type="referral",
            referral_id=referral_record.id,
        ),
    )

    referral_record.status = "scheduled"

    db_session.flush()

    assert appointment.appointment_type == "referral"
    assert appointment.referral_id == referral_record.id
    assert referral_record.status == "scheduled"


def test_create_follow_up_appointment(
    db_session,
    referral_context,
    follow_up_record,
):
    appointment = save(
        db_session,
        build_appointment(
            referral_context,
            appointment_type="follow_up",
            follow_up_id=follow_up_record.id,
            doctor_id=referral_context["doctor"].id,
            hospital_id=referral_context["hospital"].id,
        ),
    )

    follow_up_record.status = "scheduled"

    db_session.flush()

    assert appointment.appointment_type == "follow_up"
    assert appointment.follow_up_id == follow_up_record.id
    assert follow_up_record.status == "scheduled"


def test_retrieve_patient_appointments(
    db_session,
    referral_context,
):
    save(
        db_session,
        build_appointment(referral_context, number=1),
    )

    save(
        db_session,
        build_appointment(referral_context, number=2),
    )

    appointments = db_session.execute(
        select(Appointment).where(
            Appointment.patient_id
            == referral_context["patient"].id
        )
    ).scalars().all()

    assert len(appointments) == 2


def test_duplicate_appointment_code(
    db_session,
    referral_context,
    appointment_record,
):
    duplicate = build_appointment(referral_context)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_appointments_appointment_code",
    )


def test_confirm_appointment(
    db_session,
    appointment_record,
):
    appointment_record.status = "confirmed"
    appointment_record.confirmed_at = utc_now()

    db_session.flush()
    db_session.refresh(appointment_record)

    assert appointment_record.status == "confirmed"
    assert appointment_record.confirmed_at is not None


def test_check_in_appointment(
    db_session,
    appointment_record,
):
    appointment_record.confirmed_at = utc_now()

    appointment_record.checked_in_at = (
        appointment_record.scheduled_start_at
    )

    appointment_record.status = "checked_in"

    db_session.flush()
    db_session.refresh(appointment_record)

    assert appointment_record.status == "checked_in"
    assert appointment_record.checked_in_at is not None


def test_complete_appointment(
    db_session,
    referral_context,
    appointment_record,
):
    target_visit = create_target_visit(
        db_session,
        referral_context,
    )

    appointment_record.scheduled_start_at = (
        target_visit.visit_date
    )

    appointment_record.scheduled_end_at = (
        target_visit.completed_at
    )

    appointment_record.status = "completed"
    appointment_record.completed_at = target_visit.completed_at
    appointment_record.completed_visit_id = target_visit.id

    db_session.flush()
    db_session.refresh(appointment_record)

    assert appointment_record.status == "completed"
    assert appointment_record.completed_visit_id == target_visit.id


def test_cancel_appointment(
    db_session,
    appointment_record,
):
    appointment_record.status = "cancelled"
    appointment_record.cancelled_at = utc_now()
    appointment_record.cancellation_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(appointment_record)

    assert appointment_record.status == "cancelled"
    assert appointment_record.cancelled_at is not None


def test_appointment_no_show(
    db_session,
    appointment_record,
):
    appointment_record.scheduled_start_at = (
        utc_now() - timedelta(days=1)
    )

    appointment_record.scheduled_end_at = (
        appointment_record.scheduled_start_at
        + timedelta(minutes=30)
    )

    appointment_record.status = "no_show"

    db_session.flush()
    db_session.refresh(appointment_record)

    assert appointment_record.status == "no_show"
    assert appointment_record.completed_visit_id is None


def test_invalid_appointment_time(
    db_session,
    referral_context,
):
    start = utc_now() + timedelta(days=1)

    appointment = build_appointment(
        referral_context,
        scheduled_start_at=start,
        scheduled_end_at=start - timedelta(minutes=30),
    )

    assert_rejected(
        db_session,
        appointment,
        3819,
        "ck_appointments_valid_appointment_time",
    )


def test_referral_appointment_without_referral(
    db_session,
    referral_context,
):
    appointment = build_appointment(
        referral_context,
        appointment_type="referral",
        referral_id=None,
    )

    assert_rejected(
        db_session,
        appointment,
        3819,
        "ck_appointments_valid_appointment_source",
    )


def test_completed_appointment_without_visit(
    db_session,
    referral_context,
):
    appointment = build_appointment(
        referral_context,
        status="completed",
        completed_at=utc_now(),
        completed_visit_id=None,
    )

    assert_rejected(
        db_session,
        appointment,
        3819,
        "ck_appointments_valid_appointment_completion",
    )


def test_appointment_with_two_sources(
    db_session,
    referral_context,
    referral_record,
    follow_up_record,
):
    appointment = build_appointment(
        referral_context,
        appointment_type="referral",
        referral_id=referral_record.id,
        follow_up_id=follow_up_record.id,
    )

    assert_rejected(
        db_session,
        appointment,
        3819,
        "ck_appointments_valid_appointment_source",
    )


# ==================================================
# FOLLOW-UP TESTS — 12 TESTS
# ==================================================


def test_create_follow_up(
    db_session,
    referral_context,
):
    follow_up = save(
        db_session,
        build_follow_up(referral_context),
    )

    db_session.refresh(follow_up)

    assert follow_up.id is not None
    assert follow_up.status == "pending"
    assert follow_up.follow_up_type == "treatment_review"
    assert follow_up.priority == "routine"

    assert (
        follow_up.source_visit_id
        == referral_context["source_visit"].id
    )


def test_retrieve_follow_up(
    db_session,
    follow_up_record,
):
    result = db_session.execute(
        select(FollowUp).where(
            FollowUp.follow_up_code
            == follow_up_record.follow_up_code
        )
    ).scalar_one()

    assert result.id == follow_up_record.id


def test_duplicate_follow_up_code(
    db_session,
    referral_context,
    follow_up_record,
):
    duplicate = build_follow_up(referral_context)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_follow_ups_follow_up_code",
    )


def test_schedule_follow_up(
    db_session,
    follow_up_record,
):
    follow_up_record.status = "scheduled"

    db_session.flush()
    db_session.refresh(follow_up_record)

    assert follow_up_record.status == "scheduled"


def test_future_follow_up_not_overdue(
    db_session,
    follow_up_record,
):
    assert follow_up_record.is_overdue is False
    assert follow_up_record.display_status == "pending"


def test_past_follow_up_is_overdue(
    db_session,
    referral_context,
):
    now = utc_now()

    follow_up = save(
        db_session,
        build_follow_up(
            referral_context,
            recommended_at=now - timedelta(days=10),
            due_at=now - timedelta(days=3),
        ),
    )

    assert follow_up.status == "pending"
    assert follow_up.is_overdue is True
    assert follow_up.display_status == "overdue"


def test_complete_follow_up(
    db_session,
    referral_context,
    follow_up_record,
):
    now = utc_now()

    completed_visit = create_visit(
        db_session,
        referral_context,
        number=2,
        visit_type="follow_up",
        visit_date=now,
        status="completed",
        completed_at=now + timedelta(minutes=20),
    )

    follow_up_record.status = "completed"
    follow_up_record.completed_at = completed_visit.completed_at
    follow_up_record.completed_visit_id = completed_visit.id
    follow_up_record.outcome_summary = (
        "Fictional treatment review completed"
    )

    db_session.flush()
    db_session.refresh(follow_up_record)

    assert follow_up_record.status == "completed"

    assert (
        follow_up_record.completed_visit_id
        == completed_visit.id
    )

    assert follow_up_record.is_overdue is False


def test_completed_past_follow_up_not_overdue(
    db_session,
    referral_context,
):
    now = utc_now()

    completed_visit = create_visit(
        db_session,
        referral_context,
        number=2,
        visit_type="follow_up",
        visit_date=now,
        status="completed",
        completed_at=now + timedelta(minutes=20),
    )

    follow_up = save(
        db_session,
        build_follow_up(
            referral_context,
            recommended_at=now - timedelta(days=10),
            due_at=now - timedelta(days=3),
            status="completed",
            completed_at=completed_visit.completed_at,
            completed_visit_id=completed_visit.id,
        ),
    )

    assert follow_up.is_overdue is False
    assert follow_up.display_status == "completed"


def test_cancel_follow_up(
    db_session,
    follow_up_record,
):
    follow_up_record.status = "cancelled"
    follow_up_record.cancelled_at = utc_now()
    follow_up_record.cancellation_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(follow_up_record)

    assert follow_up_record.status == "cancelled"
    assert follow_up_record.is_overdue is False


def test_invalid_follow_up_due_date(
    db_session,
    referral_context,
):
    now = utc_now()

    follow_up = build_follow_up(
        referral_context,
        recommended_at=now,
        due_at=now - timedelta(days=1),
    )

    db_session.add(follow_up)

    try:
        with pytest.raises(
            (IntegrityError, OperationalError)
        ) as error:
            db_session.flush()

        assert error.value.orig.args[0] == 3819

    finally:
        db_session.rollback()


def test_completed_follow_up_without_visit(
    db_session,
    referral_context,
):
    follow_up = build_follow_up(
        referral_context,
        status="completed",
        completed_at=utc_now(),
        completed_visit_id=None,
    )

    assert_rejected(
        db_session,
        follow_up,
        3819,
        "ck_follow_ups_valid_follow_up_completion",
    )


def test_cancelled_follow_up_without_reason(
    db_session,
    referral_context,
):
    follow_up = build_follow_up(
        referral_context,
        status="cancelled",
        cancelled_at=utc_now(),
        cancellation_reason=None,
    )

    assert_rejected(
        db_session,
        follow_up,
        3819,
        "ck_follow_ups_valid_follow_up_cancellation",
    )