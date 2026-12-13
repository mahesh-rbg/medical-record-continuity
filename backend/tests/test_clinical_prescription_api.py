
from datetime import timedelta

import pytest

from sqlalchemy import select, func

from app.core.config import settings
from app.database.mixins import utc_now

from app.models import (
    AuditLog,
    HospitalVisit,
    Prescription,
    PrescriptionItem,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


@pytest.fixture
def prescription_url(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    return (
        f"{base_url}/"
        f"{visit['visit_code']}/prescriptions"
    )


def medicine(**overrides):

    return {
        "medicine_name": "Fictional Medicine A",
        "generic_name": "Demo compound",
        "strength": "Demo strength",
        "dosage_form": "Tablet",
        "dose": "Demo dose",
        "frequency": "Demo frequency",
        "route": "Oral",
        "duration_days": 5,
        "quantity": 10,
        "quantity_unit": "Tablets",
        "instructions": "Fictional test only",
        **overrides,
    }


def payload(**overrides):

    return {
        "general_instructions":
            "Fictional academic prescription",

        "items": [medicine()],

        **overrides,
    }


def create_prescription(
    client,
    url,
    data=None,
):

    response = client.post(
        url,
        json=(
            payload()
            if data is None
            else data
        ),
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


def detail_url(url, prescription):

    return (
        f"{url}/"
        f"{prescription['prescription_code']}"
    )


def issue_prescription(
    client,
    url,
    prescription,
):

    response = client.post(
        f"{detail_url(url, prescription)}/issue",
        json={
            "expected_revision":
                prescription["revision"],
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()


def cancel_prescription(
    client,
    url,
    prescription,
):

    response = client.post(
        f"{detail_url(url, prescription)}/cancel",
        json={
            "expected_revision":
                prescription["revision"],

            "cancellation_reason":
                "Fictional prescription correction",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()


# ==========================================
# Creation and validation
# ==========================================


def test_create_prescription(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    assert result["status"] == "draft"
    assert result["issued_at"] is None
    assert result["cancelled_at"] is None

    assert len(result["revision"]) == 64
    assert len(result["items"]) == 1

    assert result["items"][0][
        "line_number"
    ] == 1

    assert result["items"][0][
        "medicine_name"
    ] == "Fictional Medicine A"


def test_multiple_medicines(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
        payload(
            items=[
                medicine(),
                medicine(
                    medicine_name=
                        "Fictional Medicine B"
                ),
                medicine(
                    medicine_name=
                        "Fictional Medicine C"
                ),
            ],
        ),
    )

    assert len(result["items"]) == 3

    assert [
        item["line_number"]
        for item in result["items"]
    ] == [1, 2, 3]


def test_optional_fields(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
        {
            "items": [
                {
                    "medicine_name": "Demo",
                    "dose": "Demo dose",
                    "frequency": "Demo frequency",
                    "route": "Demo route",
                },
            ],
        },
    )

    assert result["general_instructions"] is None

    assert result["items"][0][
        "duration_days"
    ] is None


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"items": []},

        payload(
            items=[medicine()] * 51
        ),

        payload(
            items=[
                medicine(medicine_name="")
            ]
        ),

        payload(
            items=[
                medicine(medicine_name="   ")
            ]
        ),

        payload(
            items=[
                medicine(
                    medicine_name="x" * 201
                )
            ]
        ),

        payload(
            items=[medicine(dose="")]
        ),

        payload(
            items=[medicine(frequency="")]
        ),

        payload(
            items=[medicine(route="")]
        ),

        payload(
            items=[
                medicine(duration_days=0)
            ]
        ),

        payload(
            items=[
                medicine(duration_days=-1)
            ]
        ),

        payload(
            items=[
                medicine(duration_days=True)
            ]
        ),

        payload(
            items=[
                medicine(duration_days="5")
            ]
        ),

        payload(
            items=[medicine(quantity=0)]
        ),

        payload(
            items=[
                medicine(quantity_unit=None)
            ]
        ),

        payload(
            items=[medicine(quantity=None)]
        ),

        payload(
            items=[
                medicine(
                    start_date="2026-01-10",
                    end_date="2026-01-01",
                )
            ]
        ),

        payload(
            items=[
                medicine(start_date="invalid")
            ]
        ),

        payload(
            items=[
                medicine(line_number=100)
            ]
        ),

        payload(
            items=[
                medicine(prescription_id=999)
            ]
        ),

        payload(status="issued"),
        payload(patient_id=999),
        payload(doctor_id=999),
        payload(visit_id=999),
        payload(hospital_id=999),
        payload(prescription_code="INJECTED"),
        payload(issued_at="2026-01-01"),
        payload(general_instructions="x" * 5001),
    ],
)
def test_invalid_payload(
    clinical_client,
    prescription_url,
    data,
):

    response = clinical_client.post(
        prescription_url,
        json=data,
    )

    assert response.status_code == 422


# ==========================================
# Retrieval
# ==========================================


def test_list_empty(
    clinical_client,
    prescription_url,
):

    response = clinical_client.get(
        prescription_url
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_prescriptions(
    clinical_client,
    prescription_url,
):

    first = create_prescription(
        clinical_client,
        prescription_url,
    )

    second = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.get(
        prescription_url
    )

    assert response.status_code == 200

    assert {
        item["prescription_code"]
        for item in response.json()
    } == {
        first["prescription_code"],
        second["prescription_code"],
    }


def test_pagination(
    clinical_client,
    prescription_url,
):

    for _ in range(3):

        create_prescription(
            clinical_client,
            prescription_url,
        )

    first = clinical_client.get(
        prescription_url,
        params={
            "offset": 0,
            "limit": 1,
        },
    ).json()

    second = clinical_client.get(
        prescription_url,
        params={
            "offset": 1,
            "limit": 1,
        },
    ).json()

    assert len(first) == 1
    assert len(second) == 1

    assert first[0][
        "prescription_code"
    ] != second[0][
        "prescription_code"
    ]


@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"limit": 0},
        {"limit": 101},
        {"offset": 100001},
    ],
)
def test_invalid_pagination(
    clinical_client,
    prescription_url,
    params,
):

    response = clinical_client.get(
        prescription_url,
        params=params,
    )

    assert response.status_code == 422


def test_retrieve_detail(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.get(
        detail_url(
            prescription_url,
            result,
        )
    )

    assert response.status_code == 200
    assert response.json() == result

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_missing_prescription(
    clinical_client,
    prescription_url,
):

    response = clinical_client.get(
        f"{prescription_url}/NOTFOUND"
    )

    assert response.status_code == 404


def test_cross_visit_isolation(
    clinical_client,
    prescription_url,
    base_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    other_visit = create_visit(
        clinical_client,
        base_url,
    )

    other_url = (
        f"{base_url}/"
        f"{other_visit['visit_code']}"
        "/prescriptions"
    )

    response = clinical_client.get(
        detail_url(
            other_url,
            result,
        )
    )

    assert response.status_code == 404


# ==========================================
# Draft editing
# ==========================================


def test_update_draft(
    clinical_client,
    prescription_url,
    db_session,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.patch(
        detail_url(
            prescription_url,
            result,
        ),
        json=payload(
            expected_revision=result["revision"],

            general_instructions="Updated",

            items=[
                medicine(
                    medicine_name=
                        "Fictional Medicine B"
                ),
                medicine(
                    medicine_name=
                        "Fictional Medicine C"
                ),
            ],
        ),
    )

    assert response.status_code == 200, (
        response.text
    )

    updated = response.json()

    assert updated["status"] == "draft"

    assert updated["revision"] != (
        result["revision"]
    )

    assert updated[
        "general_instructions"
    ] == "Updated"

    assert len(updated["items"]) == 2

    assert db_session.scalar(
        select(func.count(PrescriptionItem.id))
    ) == 2


def test_stale_revision(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    url = detail_url(
        prescription_url,
        result,
    )

    first = clinical_client.patch(
        url,
        json=payload(
            expected_revision=result["revision"],
            general_instructions="First update",
        ),
    )

    assert first.status_code == 200

    second = clinical_client.patch(
        url,
        json=payload(
            expected_revision=result["revision"],
            general_instructions="Stale update",
        ),
    )

    assert second.status_code == 409


def test_no_change_rejected(
    clinical_client,
    prescription_url,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.patch(
        detail_url(
            prescription_url,
            result,
        ),
        json=payload(
            expected_revision=result["revision"],
        ),
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "revision",
    [
        "",
        "invalid",
        "x" * 64,
        "a" * 63,
        "a" * 65,
        None,
    ],
)
def test_invalid_revision(
    clinical_client,
    prescription_url,
    revision,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.patch(
        detail_url(
            prescription_url,
            result,
        ),
        json=payload(
            expected_revision=revision,
        ),
    )

    assert response.status_code == 422


# ==========================================
# Issue and cancellation
# ==========================================


def test_issue_prescription(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    assert issued["status"] == "issued"
    assert issued["issued_at"] is not None

    assert issued["items"] == draft["items"]

    assert issued["revision"] != (
        draft["revision"]
    )


def test_duplicate_issue_rejected(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    response = clinical_client.post(
        f"{detail_url(prescription_url, issued)}/issue",
        json={
            "expected_revision":
                issued["revision"],
        },
    )

    assert response.status_code == 409


def test_issue_stale_revision(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.post(
        f"{detail_url(prescription_url, draft)}/issue",
        json={
            "expected_revision": "a" * 64,
        },
    )

    assert response.status_code == 409


def test_cancel_draft(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    cancelled = cancel_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    assert cancelled["status"] == "cancelled"
    assert cancelled["issued_at"] is None

    assert cancelled["cancelled_at"] is not None
    assert cancelled["items"] == draft["items"]


def test_cancel_issued_prescription(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    cancelled = cancel_prescription(
        clinical_client,
        prescription_url,
        issued,
    )

    assert cancelled["status"] == "cancelled"

    assert cancelled["issued_at"] == (
        issued["issued_at"]
    )

    assert cancelled["items"] == issued["items"]

    assert cancelled[
        "cancellation_reason"
    ] == "Fictional prescription correction"


@pytest.mark.parametrize(
    "target_status",
    ["issued", "cancelled"],
)
def test_non_draft_cannot_be_edited(
    clinical_client,
    prescription_url,
    target_status,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    if target_status == "issued":

        result = issue_prescription(
            clinical_client,
            prescription_url,
            result,
        )

    else:

        result = cancel_prescription(
            clinical_client,
            prescription_url,
            result,
        )

    response = clinical_client.patch(
        detail_url(
            prescription_url,
            result,
        ),
        json=payload(
            expected_revision=result["revision"],
            general_instructions="Edit attempt",
        ),
    )

    assert response.status_code == 409


def test_cancelled_cannot_be_issued(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    cancelled = cancel_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    response = clinical_client.post(
        f"{detail_url(prescription_url, cancelled)}/issue",
        json={
            "expected_revision":
                cancelled["revision"],
        },
    )

    assert response.status_code == 409


def test_duplicate_cancellation(
    clinical_client,
    prescription_url,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    cancelled = cancel_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    response = clinical_client.post(
        f"{detail_url(prescription_url, cancelled)}/cancel",
        json={
            "expected_revision":
                cancelled["revision"],

            "cancellation_reason":
                "Duplicate cancellation",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "reason",
    [
        "",
        "   ",
        "abc",
        "x" * 501,
        None,
    ],
)
def test_invalid_cancellation_reason(
    clinical_client,
    prescription_url,
    reason,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.post(
        f"{detail_url(prescription_url, result)}/cancel",
        json={
            "expected_revision":
                result["revision"],

            "cancellation_reason": reason,
        },
    )

    assert response.status_code == 422


# ==========================================
# Authorization
# ==========================================


@pytest.mark.parametrize(
    "operation",
    ["create", "update", "issue", "cancel"],
)
def test_write_requires_csrf(
    clinical_client,
    prescription_url,
    operation,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    url = detail_url(
        prescription_url,
        result,
    )

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    if operation == "create":

        response = clinical_client.post(
            prescription_url,
            json=payload(),
        )

    elif operation == "update":

        response = clinical_client.patch(
            url,
            json=payload(
                expected_revision=result["revision"],
            ),
        )

    elif operation == "issue":

        response = clinical_client.post(
            f"{url}/issue",
            json={
                "expected_revision":
                    result["revision"],
            },
        )

    else:

        response = clinical_client.post(
            f"{url}/cancel",
            json={
                "expected_revision":
                    result["revision"],

                "cancellation_reason":
                    "Demo cancellation",
            },
        )

    assert response.status_code == 403


def test_missing_session(
    clinical_client,
    prescription_url,
):

    clinical_client.cookies.clear()

    response = clinical_client.get(
        prescription_url
    )

    assert response.status_code == 401


def test_revoked_grant(
    clinical_client,
    clinical_context,
    prescription_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Test revocation"

    db_session.commit()

    response = clinical_client.post(
        prescription_url,
        json=payload(),
    )

    assert response.status_code == 403


def test_expired_grant(
    clinical_client,
    clinical_context,
    prescription_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.created_at = (
        utc_now() - timedelta(minutes=10)
    )

    grant.expires_at = (
        utc_now() - timedelta(minutes=1)
    )

    db_session.commit()

    response = clinical_client.get(
        prescription_url
    )

    assert response.status_code == 403


def test_other_doctor_visit(
    clinical_client,
    clinical_context,
    base_url,
    db_session,
):

    from tests.test_identity_models import (
        create_doctor,
        create_affiliation,
    )

    doctor = create_doctor(
        db_session,
        number=904,
    )

    create_affiliation(
        db_session,
        doctor,
        clinical_context["hospital"],
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERPRESCRIPTION",

        patient_id=(
            clinical_context["patient"].id
        ),

        doctor_id=doctor.id,

        hospital_id=(
            clinical_context["hospital"].id
        ),

        visit_date=utc_now(),
        visit_type="outpatient",
        chief_complaint="Demo",
        status="in_progress",
    )

    db_session.add(visit)
    db_session.commit()

    url = (
        f"{base_url}/"
        f"{visit.visit_code}/prescriptions"
    )

    assert clinical_client.get(
        url
    ).status_code == 404

    assert clinical_client.post(
        url,
        json=payload(),
    ).status_code == 404


# ==========================================
# Visit lifecycle
# ==========================================


def test_completed_visit_rejects_creation(
    clinical_client,
    prescription_url,
    db_session,
):

    visit_code = (
        prescription_url.split("/")[-2]
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == visit_code
        )
    )

    visit.status = "completed"

    visit.completed_at = max(
        utc_now(),
        visit.visit_date,
    )

    db_session.commit()

    response = clinical_client.post(
        prescription_url,
        json=payload(),
    )

    assert response.status_code == 409


def test_cancelled_visit_rejects_creation(
    clinical_client,
    prescription_url,
):

    visit_url = prescription_url.rsplit(
        "/",
        1,
    )[0]

    response = clinical_client.post(
        f"{visit_url}/cancel",
        json={
            "cancellation_reason":
                "Accidental consultation",
        },
    )

    assert response.status_code == 200

    response = clinical_client.post(
        prescription_url,
        json=payload(),
    )

    assert response.status_code == 409


def test_prescription_prevents_visit_cancellation(
    clinical_client,
    prescription_url,
):

    create_prescription(
        clinical_client,
        prescription_url,
    )

    visit_url = prescription_url.rsplit(
        "/",
        1,
    )[0]

    response = clinical_client.post(
        f"{visit_url}/cancel",
        json={
            "cancellation_reason":
                "Cancellation attempt",
        },
    )

    assert response.status_code == 409


def test_cancel_after_visit_completion(
    clinical_client,
    prescription_url,
    db_session,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    visit_code = (
        prescription_url.split("/")[-2]
    )

    visit = db_session.scalar(
        select(HospitalVisit).where(
            HospitalVisit.visit_code
            == visit_code
        )
    )

    visit.status = "completed"

    visit.completed_at = max(
        utc_now(),
        visit.visit_date,
    )

    db_session.commit()

    cancelled = cancel_prescription(
        clinical_client,
        prescription_url,
        issued,
    )

    assert cancelled["status"] == "cancelled"


# ==========================================
# Audit and atomic transactions
# ==========================================


def test_lifecycle_audit(
    clinical_client,
    clinical_context,
    prescription_url,
    db_session,
):

    draft = create_prescription(
        clinical_client,
        prescription_url,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_url,
        draft,
    )

    cancel_prescription(
        clinical_client,
        prescription_url,
        issued,
    )

    prescription = db_session.scalar(
        select(Prescription).where(
            Prescription.prescription_code
            == draft["prescription_code"]
        )
    )

    audits = list(
        db_session.scalars(
            select(AuditLog).where(
                AuditLog.resource_type
                == "prescription",

                AuditLog.resource_id
                == prescription.id,
            )
        ).all()
    )

    assert {
        audit.action
        for audit in audits
    } >= {
        "prescription_created",
        "prescription_issued",
        "prescription_cancelled",
    }

    for audit in audits:

        assert audit.actor_doctor_id == (
            clinical_context["doctor"].id
        )

        assert audit.target_patient_id == (
            clinical_context["patient"].id
        )


def test_create_audit_failure_rolls_back(
    clinical_client,
    prescription_url,
    db_session,
    monkeypatch,
):

    def failing_audit(*args, **kwargs):

        raise RuntimeError(
            "Simulated audit failure"
        )

    monkeypatch.setattr(
        "app.services.clinical_transaction_service."
        "audit_clinical_operation",
        failing_audit,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated audit failure",
    ):

        clinical_client.post(
            prescription_url,
            json=payload(),
        )

    assert db_session.scalar(
        select(func.count(Prescription.id))
    ) == 0

    assert db_session.scalar(
        select(func.count(PrescriptionItem.id))
    ) == 0


def test_update_audit_failure_rolls_back(
    clinical_client,
    prescription_url,
    db_session,
    monkeypatch,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    def failing_audit(*args, **kwargs):

        raise RuntimeError(
            "Simulated audit failure"
        )

    monkeypatch.setattr(
        "app.services.clinical_transaction_service."
        "audit_clinical_operation",
        failing_audit,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated audit failure",
    ):

        clinical_client.patch(
            detail_url(
                prescription_url,
                result,
            ),
            json=payload(
                expected_revision=result["revision"],

                items=[
                    medicine(
                        medicine_name=
                            "Failed replacement"
                    ),
                ],
            ),
        )

    items = list(
        db_session.scalars(
            select(PrescriptionItem)
        ).all()
    )

    assert len(items) == 1

    assert items[0].medicine_name == (
        "Fictional Medicine A"
    )


def test_issue_audit_failure_rolls_back(
    clinical_client,
    prescription_url,
    db_session,
    monkeypatch,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    def failing_audit(*args, **kwargs):

        raise RuntimeError(
            "Simulated audit failure"
        )

    monkeypatch.setattr(
        "app.services.clinical_transaction_service."
        "audit_clinical_operation",
        failing_audit,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated audit failure",
    ):

        clinical_client.post(
            f"{detail_url(prescription_url, result)}/issue",
            json={
                "expected_revision":
                    result["revision"],
            },
        )

    prescription = db_session.scalar(
        select(Prescription).where(
            Prescription.prescription_code
            == result["prescription_code"]
        )
    )

    assert prescription.status == "draft"
    assert prescription.issued_at is None


@pytest.mark.parametrize(
    "method",
    ["DELETE", "PUT"],
)
def test_destructive_methods_unavailable(
    clinical_client,
    prescription_url,
    method,
):

    result = create_prescription(
        clinical_client,
        prescription_url,
    )

    response = clinical_client.request(
        method,
        detail_url(
            prescription_url,
            result,
        ),
    )

    assert response.status_code == 405
