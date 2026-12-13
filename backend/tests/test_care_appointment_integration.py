
import pytest

from tests.test_clinical_care_api import (
    clinical_context,
    clinical_client,
    base_url,
    care_prefix,
    target_context,
    referral_payload,
    follow_up_payload,
    referral,
    follow_up,
    switch_identity,
)

from tests.test_clinical_appointment_api import (
    appointment_payload,
    referral_appointment,
    follow_up_appointment,
    transition,
    get_appointment,
)

from app.database.mixins import utc_now
from datetime import timedelta


def get_recommendation(client, prefix, endpoint, code):
    response = client.get(f"{prefix}/{endpoint}")

    assert response.status_code == 200, response.text

    code_field = (
        "referral_code"
        if endpoint == "referrals"
        else "follow_up_code"
    )

    return next(
        item for item in response.json()
        if item[code_field] == code
    )


def test_scheduled_referral_hides_target_actions(
    clinical_client,
    target_context,
    referral,
    referral_appointment,
):
    item = get_recommendation(
        clinical_client,
        target_context["prefix"],
        "referrals",
        referral["referral_code"],
    )

    assert item["status"] == "scheduled"
    assert item["allowed_actions"] == []


def test_scheduled_referral_hides_source_actions(
    clinical_client,
    clinical_context,
    care_prefix,
    referral,
    referral_appointment,
):
    switch_identity(
        clinical_client,
        clinical_context["credentials"],
    )

    item = get_recommendation(
        clinical_client,
        care_prefix,
        "referrals",
        referral["referral_code"],
    )

    assert item["status"] == "scheduled"
    assert item["allowed_actions"] == []


def test_scheduled_follow_up_hides_actions(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
):
    item = get_recommendation(
        clinical_client,
        care_prefix,
        "follow-ups",
        follow_up["follow_up_code"],
    )

    assert item["status"] == "scheduled"
    assert item["allowed_actions"] == []


def test_confirmed_referral_hides_actions(
    clinical_client,
    target_context,
    referral,
    referral_appointment,
):
    prefix = target_context["prefix"]

    response = transition(
        clinical_client,
        prefix,
        referral_appointment,
        "confirm",
    )

    assert response.status_code == 200, response.text

    item = get_recommendation(
        clinical_client,
        prefix,
        "referrals",
        referral["referral_code"],
    )

    assert item["allowed_actions"] == []


def test_confirmed_follow_up_hides_actions(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
):
    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "confirm",
    )

    assert response.status_code == 200, response.text

    item = get_recommendation(
        clinical_client,
        care_prefix,
        "follow-ups",
        follow_up["follow_up_code"],
    )

    assert item["allowed_actions"] == []


def test_checked_in_follow_up_hides_actions(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
    db_session,
):
    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "confirm",
    )

    assert response.status_code == 200, response.text

    appointment = get_appointment(
        db_session,
        follow_up_appointment,
    )

    appointment.scheduled_start_at = (
        utc_now() - timedelta(minutes=1)
    )

    appointment.scheduled_end_at = (
        utc_now() + timedelta(minutes=30)
    )

    db_session.commit()

    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "check_in",
    )

    assert response.status_code == 200, response.text

    item = get_recommendation(
        clinical_client,
        care_prefix,
        "follow-ups",
        follow_up["follow_up_code"],
    )

    assert item["allowed_actions"] == []


def test_cancelled_referral_appointment_restores_actions(
    clinical_client,
    clinical_context,
    care_prefix,
    target_context,
    referral,
    referral_appointment,
):
    prefix = target_context["prefix"]

    response = transition(
        clinical_client,
        prefix,
        referral_appointment,
        "cancel",
        reason="Fictional integration rescheduling",
    )

    assert response.status_code == 200, response.text

    target_item = get_recommendation(
        clinical_client,
        prefix,
        "referrals",
        referral["referral_code"],
    )

    assert target_item["status"] == "accepted"
    assert target_item["allowed_actions"] == ["complete"]

    switch_identity(
        clinical_client,
        clinical_context["credentials"],
    )

    source_item = get_recommendation(
        clinical_client,
        care_prefix,
        "referrals",
        referral["referral_code"],
    )

    assert source_item["allowed_actions"] == ["cancel"]


def test_cancelled_follow_up_appointment_restores_actions(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
):
    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "cancel",
        reason="Fictional integration rescheduling",
    )

    assert response.status_code == 200, response.text

    item = get_recommendation(
        clinical_client,
        care_prefix,
        "follow-ups",
        follow_up["follow_up_code"],
    )

    assert item["status"] == "pending"
    assert set(item["allowed_actions"]) == {
        "cancel", "complete"
    }


def test_referral_completion_still_blocked(
    clinical_client,
    target_context,
    referral,
    referral_appointment,
):
    response = clinical_client.post(
        f"{target_context['prefix']}/referrals/"
        f"{referral['referral_code']}/transition",
        json={
            "action": "complete",
            "reason": "Fictional completion attempt",
        },
    )

    assert response.status_code == 409
    assert "active appointment" in response.text.lower()


def test_referral_cancellation_still_blocked(
    clinical_client,
    clinical_context,
    care_prefix,
    referral,
    referral_appointment,
):
    switch_identity(
        clinical_client,
        clinical_context["credentials"],
    )

    response = clinical_client.post(
        f"{care_prefix}/referrals/"
        f"{referral['referral_code']}/transition",
        json={
            "action": "cancel",
            "reason": "Fictional cancellation attempt",
        },
    )

    assert response.status_code == 409
    assert "active appointment" in response.text.lower()


@pytest.mark.parametrize("action", ["cancel", "complete"])
def test_follow_up_transitions_still_blocked(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
    action,
):
    response = clinical_client.post(
        f"{care_prefix}/follow-ups/"
        f"{follow_up['follow_up_code']}/transition",
        json={
            "action": action,
            "reason": "Fictional integration transition",
        },
    )

    assert response.status_code == 409
    assert "active appointment" in response.text.lower()


def test_no_show_restores_follow_up_actions(
    clinical_client,
    care_prefix,
    follow_up,
    follow_up_appointment,
    db_session,
):
    appointment = get_appointment(
        db_session,
        follow_up_appointment,
    )

    appointment.scheduled_start_at = (
        utc_now() - timedelta(hours=1)
    )

    appointment.scheduled_end_at = (
        utc_now() - timedelta(minutes=10)
    )

    db_session.commit()

    response = transition(
        clinical_client,
        care_prefix,
        follow_up_appointment,
        "no_show",
    )

    assert response.status_code == 200, response.text

    item = get_recommendation(
        clinical_client,
        care_prefix,
        "follow-ups",
        follow_up["follow_up_code"],
    )

    assert item["status"] == "pending"
    assert set(item["allowed_actions"]) == {
        "cancel", "complete"
    }
