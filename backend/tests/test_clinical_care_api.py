
from datetime import timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.database.mixins import utc_now
from app.models import AuditLog, Referral, FollowUp
from app.services.session_service import create_session
from app.services.patient_access_service import create_access_grant

from tests.test_identity_models import (
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


def future_date(days=7):
    return (
        utc_now() + timedelta(days=days)
    ).replace(tzinfo=timezone.utc).isoformat()


def switch_identity(client, credentials):
    client.cookies.set(
        settings.SESSION_COOKIE_NAME,
        credentials.session_token,
    )
    client.cookies.set(
        settings.CSRF_COOKIE_NAME,
        credentials.csrf_token,
    )
    client.headers.update({
        settings.CSRF_HEADER_NAME:
            credentials.csrf_token,
    })


@pytest.fixture
def care_prefix(base_url):
    return base_url.rsplit("/", 1)[0]


@pytest.fixture
def target_context(db_session, clinical_context):
    doctor = create_doctor(db_session, number=902)
    hospital = create_hospital(db_session, number=902)

    create_affiliation(db_session, doctor, hospital)

    credentials = create_session(
        db_session,
        role="doctor",
        doctor_id=doctor.id,
    )

    patient = clinical_context["patient"]

    grant = create_access_grant(
        db_session,
        session=credentials.session,
        patient=patient,
        hospital_id=hospital.id,
        access_reason="Fictional specialist care testing",
        verification_method="dob",
        verified_dob=patient.date_of_birth,
    )

    db_session.commit()

    return {
        "doctor": doctor,
        "hospital": hospital,
        "credentials": credentials,
        "grant": grant,
        "prefix": f"/api/doctor/clinical/{grant.id}",
    }


@pytest.fixture
def referral_payload(
    clinical_client, base_url, target_context
):
    visit = create_visit(clinical_client, base_url)

    return {
        "source_visit_code": visit["visit_code"],
        "target_doctor_id": target_context["doctor"].id,
        "target_hospital_id": target_context["hospital"].id,
        "referral_reason": "Fictional specialist evaluation",
        "clinical_summary": "Fictional clinical summary",
        "priority": "routine",
        "recommended_by": future_date(),
    }


@pytest.fixture
def follow_up_payload(
    clinical_client, base_url, clinical_context
):
    visit = create_visit(clinical_client, base_url)

    return {
        "source_visit_code": visit["visit_code"],
        "target_doctor_id": clinical_context["doctor"].id,
        "target_hospital_id": clinical_context["hospital"].id,
        "follow_up_type": "treatment_review",
        "reason": "Fictional treatment progress review",
        "instructions": "Bring fictional investigation reports",
        "priority": "routine",
        "due_at": future_date(14),
    }


def post_created(client, url, payload):
    response = client.post(url, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def referral(
    clinical_client, care_prefix, referral_payload
):
    return post_created(
        clinical_client,
        f"{care_prefix}/referrals",
        referral_payload,
    )


@pytest.fixture
def follow_up(
    clinical_client, care_prefix, follow_up_payload
):
    return post_created(
        clinical_client,
        f"{care_prefix}/follow-ups",
        follow_up_payload,
    )


def test_care_targets(
    clinical_client, care_prefix, target_context
):
    response = clinical_client.get(
        f"{care_prefix}/care-targets"
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"

    assert any(
        item["doctor_id"] == target_context["doctor"].id
        and item["hospital_id"] == target_context["hospital"].id
        for item in response.json()
    )


def test_referral_creation(referral):
    assert referral["status"] == "pending"
    assert referral["referral_code"].startswith("REF")
    assert referral["allowed_actions"] == ["cancel"]


def test_referral_persistence(
    referral, target_context, db_session
):
    item = db_session.scalar(
        select(Referral).where(
            Referral.referral_code == referral["referral_code"]
        )
    )

    assert item is not None
    assert item.target_doctor_id == target_context["doctor"].id
    assert item.target_hospital_id == target_context["hospital"].id


def test_referral_creation_audit(
    referral, db_session, clinical_context
):
    item = db_session.scalar(
        select(Referral).where(
            Referral.referral_code == referral["referral_code"]
        )
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "referral_created",
            AuditLog.resource_id == item.id,
            AuditLog.resource_type == "referral",
        )
    )

    assert audit is not None
    assert audit.outcome == "success"
    assert audit.target_patient_id == clinical_context["patient"].id


def test_referral_source_visibility(
    clinical_client, care_prefix, referral
):
    response = clinical_client.get(
        f"{care_prefix}/referrals"
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()) == 1
    assert response.json()[0]["referral_code"] == referral["referral_code"]


def test_referral_target_visibility(
    clinical_client, target_context, referral
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    response = clinical_client.get(
        f"{target_context['prefix']}/referrals"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    item = response.json()[0]

    assert item["referral_code"] == referral["referral_code"]
    assert set(item["allowed_actions"]) == {"accept", "decline"}


def test_referral_acceptance(
    clinical_client, target_context, referral
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    url = (
        f"{target_context['prefix']}/referrals/"
        f"{referral['referral_code']}/transition"
    )

    response = clinical_client.post(
        url, json={"action": "accept"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "accepted"
    assert response.json()["accepted_at"] is not None
    assert response.json()["allowed_actions"] == ["complete"]

    repeated = clinical_client.post(
        url, json={"action": "accept"}
    )

    assert repeated.status_code == 409


def test_source_cannot_accept_referral(
    clinical_client, care_prefix, referral
):
    response = clinical_client.post(
        f"{care_prefix}/referrals/"
        f"{referral['referral_code']}/transition",
        json={"action": "accept"},
    )

    assert response.status_code == 404


def test_referral_decline(
    clinical_client, target_context, referral
):
    switch_identity(
        clinical_client, target_context["credentials"]
    )

    response = clinical_client.post(
        f"{target_context['prefix']}/referrals/"
        f"{referral['referral_code']}/transition",
        json={
            "action": "decline",
            "reason": "Fictional specialist unavailable",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "declined"
    assert response.json()["closure_reason"] is not None
    assert response.json()["allowed_actions"] == []


def test_referral_cancellation(
    clinical_client, care_prefix, referral
):
    response = clinical_client.post(
        f"{care_prefix}/referrals/"
        f"{referral['referral_code']}/transition",
        json={
            "action": "cancel",
            "reason": "Fictional referral no longer required",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "cancelled"
    assert response.json()["allowed_actions"] == []


def test_same_provider_referral_rejected(
    clinical_client,
    care_prefix,
    clinical_context,
    referral_payload,
):
    referral_payload.update({
        "target_doctor_id": clinical_context["doctor"].id,
        "target_hospital_id": clinical_context["hospital"].id,
    })

    response = clinical_client.post(
        f"{care_prefix}/referrals",
        json=referral_payload,
    )

    assert response.status_code == 409


def test_past_referral_date_rejected(
    clinical_client, care_prefix, referral_payload
):
    referral_payload["recommended_by"] = future_date(-1)

    response = clinical_client.post(
        f"{care_prefix}/referrals",
        json=referral_payload,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "field,value",
    [
        ("referral_reason", ""),
        ("priority", "invalid"),
        ("target_doctor_id", 0),
        ("target_hospital_id", -1),
        ("status", "accepted"),
        ("recommended_by", "2026-12-20T10:00:00"),
    ],
)
def test_invalid_referral_payload(
    clinical_client,
    care_prefix,
    referral_payload,
    field,
    value,
):
    referral_payload[field] = value

    response = clinical_client.post(
        f"{care_prefix}/referrals",
        json=referral_payload,
    )

    assert response.status_code == 422


def test_follow_up_creation(follow_up):
    assert follow_up["status"] == "pending"
    assert follow_up["follow_up_code"].startswith("FUP")
    assert follow_up["is_overdue"] is False
    assert set(follow_up["allowed_actions"]) == {
        "cancel", "complete"
    }


def test_follow_up_persistence(
    follow_up, db_session, clinical_context
):
    item = db_session.scalar(
        select(FollowUp).where(
            FollowUp.follow_up_code == follow_up["follow_up_code"]
        )
    )

    assert item is not None
    assert item.target_doctor_id == clinical_context["doctor"].id


def test_follow_up_visibility(
    clinical_client, care_prefix, follow_up
):
    response = clinical_client.get(
        f"{care_prefix}/follow-ups"
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()) == 1
    assert response.json()[0]["follow_up_code"] == follow_up["follow_up_code"]


def test_follow_up_cancellation(
    clinical_client, care_prefix, follow_up
):
    response = clinical_client.post(
        f"{care_prefix}/follow-ups/"
        f"{follow_up['follow_up_code']}/transition",
        json={
            "action": "cancel",
            "reason": "Fictional review cancelled",
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None
    assert response.json()["allowed_actions"] == []


def test_follow_up_completion_requires_visit(
    clinical_client, care_prefix, follow_up
):
    response = clinical_client.post(
        f"{care_prefix}/follow-ups/"
        f"{follow_up['follow_up_code']}/transition",
        json={
            "action": "complete",
            "reason": "Fictional treatment review completed",
        },
    )

    assert response.status_code == 409


def test_past_follow_up_rejected(
    clinical_client, care_prefix, follow_up_payload
):
    follow_up_payload["due_at"] = future_date(-1)

    response = clinical_client.post(
        f"{care_prefix}/follow-ups",
        json=follow_up_payload,
    )

    assert response.status_code == 409


def test_referral_missing_csrf(
    clinical_client, care_prefix, referral_payload
):
    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME, None
    )

    response = clinical_client.post(
        f"{care_prefix}/referrals",
        json=referral_payload,
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "endpoint",
    ["referrals", "follow-ups", "care-targets"],
)
def test_care_missing_session(
    clinical_client, care_prefix, endpoint
):
    clinical_client.cookies.clear()

    response = clinical_client.get(
        f"{care_prefix}/{endpoint}"
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    ["referrals", "follow-ups", "care-targets"],
)
def test_care_revoked_grant(
    clinical_client,
    clinical_context,
    care_prefix,
    db_session,
    endpoint,
):
    grant = clinical_context["grant"]
    grant.revoked_at = utc_now()
    grant.revocation_reason = "Fictional test revocation"

    db_session.commit()

    response = clinical_client.get(
        f"{care_prefix}/{endpoint}"
    )

    assert response.status_code == 403
