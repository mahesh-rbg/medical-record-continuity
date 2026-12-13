
from datetime import timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.database.mixins import utc_now
from app.models import Appointment, AuditLog, HospitalVisit

from tests.test_clinical_care_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
    care_prefix,
    target_context,
    referral_payload,
    follow_up_payload,
    referral,
    follow_up,
    switch_identity,
    post_created,
)


def iso(value):
    return value.replace(
        tzinfo=timezone.utc
    ).isoformat()


@pytest.fixture
def appointment_payload():
    start = (
        utc_now() + timedelta(days=7)
    ).replace(microsecond=0)

    return {
        "appointment_type": "consultation",
        "appointment_reason": "Fictional consultation",
        "scheduled_start_at": iso(start),
        "scheduled_end_at": iso(
            start + timedelta(minutes=30)
        ),
        "notes": "Fictional appointment notes",
    }


@pytest.fixture
def appointment(
    clinical_client, care_prefix, appointment_payload
):
    return post_created(
        clinical_client,
        f"{care_prefix}/appointments",
        appointment_payload,
    )


def transition(client, prefix, item, action, **extra):
    return client.post(
        f"{prefix}/appointments/"
        f"{item['appointment_code']}/transition",
        json={"action": action, **extra},
    )


def get_appointment(db, item):
    return db.scalar(
        select(Appointment).where(
            Appointment.appointment_code
            == item["appointment_code"]
        )
    )


def test_appointment_creation(appointment):
    assert appointment["status"] == "scheduled"
    assert appointment["appointment_code"].startswith("APT")
    assert set(appointment["allowed_actions"]) == {
        "confirm", "cancel"
    }
    assert appointment["referral_code"] is None
    assert appointment["follow_up_code"] is None


def test_appointment_persistence(
    appointment, clinical_context, db_session
):
    item = get_appointment(db_session, appointment)

    assert item is not None
    assert item.patient_id == clinical_context["patient"].id
    assert item.doctor_id == clinical_context["doctor"].id
    assert item.hospital_id == clinical_context["hospital"].id


def test_appointment_audit(
    appointment, db_session, clinical_context
):
    item = get_appointment(db_session, appointment)

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "appointment_created",
            AuditLog.resource_type == "appointment",
            AuditLog.resource_id == item.id,
        )
    )

    assert audit is not None
    assert audit.outcome == "success"
    assert audit.target_patient_id == clinical_context["patient"].id


def test_appointment_listing(
    clinical_client, care_prefix, appointment
):
    response = clinical_client.get(
        f"{care_prefix}/appointments"
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()) == 1
    assert response.json()[0]["appointment_code"] == appointment["appointment_code"]


def test_appointment_confirmation(
    clinical_client, care_prefix, appointment
):
    response = transition(
        clinical_client, care_prefix, appointment, "confirm"
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "confirmed"
    assert response.json()["confirmed_at"] is not None
    assert response.json()["allowed_actions"] == ["cancel"]


def test_duplicate_confirmation_rejected(
    clinical_client, care_prefix, appointment
):
    first = transition(
        clinical_client, care_prefix, appointment, "confirm"
    )
    assert first.status_code == 200

    second = transition(
        clinical_client, care_prefix, appointment, "confirm"
    )
    assert second.status_code == 409


def test_early_check_in_rejected(
    clinical_client, care_prefix, appointment
):
    response = transition(
        clinical_client, care_prefix, appointment, "confirm"
    )
    assert response.status_code == 200

    response = transition(
        clinical_client, care_prefix, appointment, "check_in"
    )
    assert response.status_code == 409


def test_early_no_show_rejected(
    clinical_client, care_prefix, appointment
):
    response = transition(
        clinical_client, care_prefix, appointment, "no_show"
    )

    assert response.status_code == 409


def test_cancellation_requires_reason(
    clinical_client, care_prefix, appointment
):
    response = transition(
        clinical_client, care_prefix, appointment, "cancel"
    )

    assert response.status_code == 409


def test_appointment_cancellation(
    clinical_client, care_prefix, appointment
):
    response = transition(
        clinical_client,
        care_prefix,
        appointment,
        "cancel",
        reason="Fictional patient requested rescheduling",
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None
    assert response.json()["allowed_actions"] == []


def test_overlap_rejected(
    clinical_client,
    care_prefix,
    appointment,
    appointment_payload,
):
    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


def test_adjacent_appointments_allowed(
    clinical_client,
    care_prefix,
    appointment,
    appointment_payload,
):
    start = (
        utc_now() + timedelta(days=7)
    ).replace(microsecond=0)

    from datetime import datetime

    start = datetime.fromisoformat(
        appointment_payload["scheduled_end_at"]
    )

    appointment_payload.update({
        "scheduled_start_at": start.isoformat(),
        "scheduled_end_at": (
            start + timedelta(minutes=30)
        ).isoformat(),
    })

    result = post_created(
        clinical_client,
        f"{care_prefix}/appointments",
        appointment_payload,
    )

    assert result["status"] == "scheduled"


def test_cancelled_slot_can_be_reused(
    clinical_client,
    care_prefix,
    appointment,
    appointment_payload,
):
    response = transition(
        clinical_client,
        care_prefix,
        appointment,
        "cancel",
        reason="Fictional rescheduling",
    )

    assert response.status_code == 200

    result = post_created(
        clinical_client,
        f"{care_prefix}/appointments",
        appointment_payload,
    )

    assert result["appointment_code"] != appointment["appointment_code"]


def test_past_appointment_rejected(
    clinical_client, care_prefix, appointment_payload
):
    start = utc_now() - timedelta(days=1)

    appointment_payload.update({
        "scheduled_start_at": iso(start),
        "scheduled_end_at": iso(
            start + timedelta(minutes=30)
        ),
    })

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


def test_invalid_time_range(
    clinical_client, care_prefix, appointment_payload
):
    appointment_payload["scheduled_end_at"] = (
        appointment_payload["scheduled_start_at"]
    )

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


def test_excessive_duration_rejected(
    clinical_client, care_prefix, appointment_payload
):
    start = utc_now() + timedelta(days=7)

    appointment_payload.update({
        "scheduled_start_at": iso(start),
        "scheduled_end_at": iso(
            start + timedelta(hours=9)
        ),
    })

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "field,value",
    [
        ("appointment_type", "invalid"),
        ("appointment_reason", ""),
        ("scheduled_start_at", "2026-12-20T10:00:00"),
        ("status", "completed"),
        ("patient_id", 999),
    ],
)
def test_invalid_appointment_payload(
    clinical_client,
    care_prefix,
    appointment_payload,
    field,
    value,
):
    appointment_payload[field] = value

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 422


def test_referral_requires_acceptance(
    clinical_client,
    target_context,
    referral,
    appointment_payload,
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    appointment_payload.update({
        "appointment_type": "referral",
        "care_code": referral["referral_code"],
    })

    response = clinical_client.post(
        f"{target_context['prefix']}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


@pytest.fixture
def referral_appointment(
    clinical_client,
    target_context,
    referral,
    appointment_payload,
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    prefix = target_context["prefix"]

    response = clinical_client.post(
        f"{prefix}/referrals/"
        f"{referral['referral_code']}/transition",
        json={"action": "accept"},
    )

    assert response.status_code == 200, response.text

    appointment_payload.update({
        "appointment_type": "referral",
        "care_code": referral["referral_code"],
    })

    return post_created(
        clinical_client,
        f"{prefix}/appointments",
        appointment_payload,
    )


def test_referral_scheduling_sync(
    clinical_client, target_context, referral_appointment
):
    response = clinical_client.get(
        f"{target_context['prefix']}/referrals"
    )

    assert response.status_code == 200
    assert response.json()[0]["status"] == "scheduled"
    assert referral_appointment["referral_code"] is not None


def test_referral_cancellation_sync(
    clinical_client, target_context, referral_appointment
):
    prefix = target_context["prefix"]

    response = transition(
        clinical_client,
        prefix,
        referral_appointment,
        "cancel",
        reason="Fictional referral rescheduling",
    )

    assert response.status_code == 200, response.text

    response = clinical_client.get(f"{prefix}/referrals")

    assert response.status_code == 200
    assert response.json()[0]["status"] == "accepted"


@pytest.fixture
def follow_up_appointment(
    clinical_client,
    care_prefix,
    follow_up,
    appointment_payload,
):
    appointment_payload.update({
        "appointment_type": "follow_up",
        "care_code": follow_up["follow_up_code"],
    })

    return post_created(
        clinical_client,
        f"{care_prefix}/appointments",
        appointment_payload,
    )


def test_follow_up_scheduling_sync(
    clinical_client, care_prefix, follow_up_appointment
):
    response = clinical_client.get(
        f"{care_prefix}/follow-ups"
    )

    assert response.status_code == 200
    assert response.json()[0]["status"] == "scheduled"
    assert follow_up_appointment["follow_up_code"] is not None


def test_follow_up_cancellation_sync(
    clinical_client, care_prefix, follow_up_appointment
):
    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "cancel",
        reason="Fictional follow-up rescheduling",
    )

    assert response.status_code == 200, response.text

    response = clinical_client.get(
        f"{care_prefix}/follow-ups"
    )

    assert response.status_code == 200
    assert response.json()[0]["status"] == "pending"


def test_active_appointment_blocks_follow_up_cancellation(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
):
    response = clinical_client.post(
        f"{care_prefix}/follow-ups/"
        f"{follow_up['follow_up_code']}/transition",
        json={
            "action": "cancel",
            "reason": "Fictional cancellation",
        },
    )

    assert response.status_code == 409


def test_duplicate_linked_appointment_rejected(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
    appointment_payload,
):
    start = utc_now() + timedelta(days=20)

    appointment_payload.update({
        "appointment_type": "follow_up",
        "care_code": follow_up["follow_up_code"],
        "scheduled_start_at": iso(start),
        "scheduled_end_at": iso(
            start + timedelta(minutes=30)
        ),
    })

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 409


def test_check_in_and_completion(
    clinical_client,
    care_prefix,
    base_url,
    appointment,
    db_session,
):
    response = transition(
        clinical_client, care_prefix, appointment, "confirm"
    )

    assert response.status_code == 200

    item = get_appointment(db_session, appointment)

    item.scheduled_start_at = utc_now() - timedelta(minutes=1)
    item.scheduled_end_at = utc_now() + timedelta(minutes=30)

    db_session.commit()

    response = transition(
        clinical_client, care_prefix, appointment, "check_in"
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "checked_in"
    assert response.json()["checked_in_at"] is not None

    visit = create_visit(clinical_client, base_url)

    record = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code == visit["visit_code"]
        )
    )

    record.status = "completed"
    record.completed_at = max(utc_now(), record.visit_date)

    db_session.commit()

    response = transition(
        clinical_client,
        care_prefix,
        appointment,
        "complete",
        completed_visit_code=visit["visit_code"],
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "completed"
    assert response.json()["completed_visit_code"] == visit["visit_code"]
    assert response.json()["allowed_actions"] == []


def test_no_show_after_end(
    clinical_client,
    care_prefix,
    appointment,
    db_session,
):
    item = get_appointment(db_session, appointment)

    item.scheduled_start_at = utc_now() - timedelta(hours=1)
    item.scheduled_end_at = utc_now() - timedelta(minutes=10)

    db_session.commit()

    response = transition(
        clinical_client, care_prefix, appointment, "no_show"
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "no_show"
    assert response.json()["allowed_actions"] == []


def test_appointment_missing_csrf(
    clinical_client, care_prefix, appointment_payload
):
    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME, None
    )

    response = clinical_client.post(
        f"{care_prefix}/appointments",
        json=appointment_payload,
    )

    assert response.status_code == 403


def test_appointment_missing_session(
    clinical_client, care_prefix
):
    clinical_client.cookies.clear()

    response = clinical_client.get(
        f"{care_prefix}/appointments"
    )

    assert response.status_code == 401


def test_appointment_revoked_grant(
    clinical_client,
    clinical_context,
    care_prefix,
    db_session,
):
    grant = clinical_context["grant"]
    grant.revoked_at = utc_now()
    grant.revocation_reason = "Fictional test revocation"

    db_session.commit()

    response = clinical_client.get(
        f"{care_prefix}/appointments"
    )

    assert response.status_code == 403


def test_other_doctor_appointment_hidden(
    clinical_client,
    target_context,
    appointment,
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    prefix = target_context["prefix"]

    response = clinical_client.get(
        f"{prefix}/appointments"
    )

    assert response.status_code == 200
    assert response.json() == []

    response = transition(
        clinical_client, prefix, appointment, "confirm"
    )

    assert response.status_code == 404
