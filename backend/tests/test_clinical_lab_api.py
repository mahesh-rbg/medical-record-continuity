
from datetime import timedelta

import pytest

from sqlalchemy import select, func

from app.core.config import settings
from app.database.mixins import utc_now

from app.models import (
    AuditLog,
    HospitalVisit,
    LabReport,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
    create_visit,
)


@pytest.fixture
def lab_url(
    clinical_client,
    base_url,
):

    visit = create_visit(
        clinical_client,
        base_url,
    )

    return (
        f"{base_url}/"
        f"{visit['visit_code']}/lab-reports"
    )


def order_payload(**overrides):

    return {
        "test_name": "Fictional blood test",
        "test_category": "Hematology",
        "laboratory_name": "Demo Laboratory",
        "specimen_type": "Blood",

        "clinical_reason":
            "Fictional academic investigation",

        "priority": "routine",

        **overrides,
    }


def create_order(
    client,
    url,
    payload=None,
):

    response = client.post(
        url,
        json=(
            order_payload()
            if payload is None
            else payload
        ),
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


def detail_url(url, report):

    return (
        f"{url}/"
        f"{report['report_code']}"
    )


def transition(
    client,
    url,
    report,
    action,
    **fields,
):

    response = client.post(
        f"{detail_url(url, report)}/{action}",

        json={
            "expected_revision":
                report["revision"],

            **fields,
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()


def complete_report(
    client,
    url,
    report,
):

    return transition(
        client,
        url,
        report,
        "complete",

        result_value="Demo result",
        result_unit="Demo unit",
        reference_range="Demo range",

        result_flag="not_applicable",

        findings="Fictional findings",
        interpretation="Fictional interpretation",
    )


def get_db_report(
    db_session,
    report_code,
):

    return db_session.scalar(
        select(LabReport).where(
            LabReport.report_code
            == report_code
        )
    )


# ==========================================
# Creation and validation
# ==========================================


def test_create_lab_order(
    clinical_client,
    clinical_context,
    lab_url,
):

    result = create_order(
        clinical_client,
        lab_url,
    )

    assert result["status"] == "ordered"

    assert result["test_name"] == (
        "Fictional blood test"
    )

    assert result["priority"] == "routine"

    assert result["ordered_at"] is not None

    assert result["sample_collected_at"] is None
    assert result["reported_at"] is None

    assert result["result_value"] is None
    assert result["result_flag"] is None

    assert result[
        "reviewed_by_doctor_name"
    ] is None

    assert len(result["revision"]) == 64

    assert result["doctor_code"] == (
        clinical_context["doctor"].doctor_code
    )


def test_minimal_order(
    clinical_client,
    lab_url,
):

    result = create_order(
        clinical_client,
        lab_url,
        {
            "test_name": "Demo investigation",
        },
    )

    assert result["priority"] == "routine"

    assert result["test_category"] is None
    assert result["specimen_type"] is None
    assert result["laboratory_name"] is None


@pytest.mark.parametrize(
    "priority",
    ["routine", "urgent", "stat"],
)
def test_valid_priority(
    clinical_client,
    lab_url,
    priority,
):

    result = create_order(
        clinical_client,
        lab_url,
        order_payload(
            priority=priority
        ),
    )

    assert result["priority"] == priority


@pytest.mark.parametrize(
    "payload",
    [
        {},
        order_payload(test_name=""),
        order_payload(test_name=" "),
        order_payload(test_name="x"),
        order_payload(test_name=123),

        order_payload(
            test_name="x" * 201
        ),

        order_payload(
            test_category="x" * 101
        ),

        order_payload(
            laboratory_name="x" * 201
        ),

        order_payload(
            specimen_type="x" * 101
        ),

        order_payload(
            clinical_reason="x" * 10001
        ),

        order_payload(priority="invalid"),
        order_payload(status="completed"),

        order_payload(patient_id=999),
        order_payload(doctor_id=999),
        order_payload(hospital_id=999),
        order_payload(visit_id=999),

        order_payload(
            report_code="INJECTED"
        ),

        order_payload(
            ordered_by_doctor_id=999
        ),

        order_payload(
            reviewed_by_doctor_id=999
        ),

        order_payload(
            result_value="Injected result"
        ),

        order_payload(
            ordered_at="2026-01-01"
        ),

        order_payload(
            reported_at="2026-01-01"
        ),
    ],
)
def test_invalid_order(
    clinical_client,
    lab_url,
    payload,
):

    response = clinical_client.post(
        lab_url,
        json=payload,
    )

    assert response.status_code == 422


def test_blank_optional_fields(
    clinical_client,
    lab_url,
):

    result = create_order(
        clinical_client,
        lab_url,
        order_payload(
            specimen_type="   ",
            clinical_reason="  ",
        ),
    )

    assert result["specimen_type"] is None
    assert result["clinical_reason"] is None


# ==========================================
# Retrieval
# ==========================================


def test_empty_list(
    clinical_client,
    lab_url,
):

    response = clinical_client.get(
        lab_url
    )

    assert response.status_code == 200
    assert response.json() == []


def test_retrieve_detail(
    clinical_client,
    lab_url,
):

    result = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.get(
        detail_url(
            lab_url,
            result,
        )
    )

    assert response.status_code == 200
    assert response.json() == result

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_multiple_orders(
    clinical_client,
    lab_url,
):

    first = create_order(
        clinical_client,
        lab_url,
    )

    second = create_order(
        clinical_client,
        lab_url,
    )

    assert first["report_code"] != (
        second["report_code"]
    )

    response = clinical_client.get(
        lab_url
    )

    assert len(response.json()) == 2


def test_status_filter(
    clinical_client,
    lab_url,
):

    first = create_order(
        clinical_client,
        lab_url,
    )

    second = create_order(
        clinical_client,
        lab_url,
    )

    transition(
        clinical_client,
        lab_url,
        second,
        "process",
    )

    response = clinical_client.get(
        lab_url,
        params={
            "status": "ordered",
        },
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0][
        "report_code"
    ] == first["report_code"]


def test_pagination(
    clinical_client,
    lab_url,
):

    for _ in range(3):

        create_order(
            clinical_client,
            lab_url,
        )

    first = clinical_client.get(
        lab_url,
        params={
            "offset": 0,
            "limit": 1,
        },
    ).json()

    second = clinical_client.get(
        lab_url,
        params={
            "offset": 1,
            "limit": 1,
        },
    ).json()

    assert len(first) == 1
    assert len(second) == 1

    assert first[0]["report_code"] != (
        second[0]["report_code"]
    )


@pytest.mark.parametrize(
    "params",
    [
        {"offset": -1},
        {"offset": 100001},
        {"limit": 0},
        {"limit": 101},
        {"status": "invalid"},
    ],
)
def test_invalid_filters(
    clinical_client,
    lab_url,
    params,
):

    response = clinical_client.get(
        lab_url,
        params=params,
    )

    assert response.status_code == 422


def test_missing_report(
    clinical_client,
    lab_url,
):

    response = clinical_client.get(
        f"{lab_url}/NOTFOUND"
    )

    assert response.status_code == 404


def test_cross_visit_isolation(
    clinical_client,
    lab_url,
    base_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    other_visit = create_visit(
        clinical_client,
        base_url,
    )

    other_url = (
        f"{base_url}/"
        f"{other_visit['visit_code']}"
        "/lab-reports"
    )

    response = clinical_client.get(
        detail_url(
            other_url,
            report,
        )
    )

    assert response.status_code == 404


# ==========================================
# Order editing
# ==========================================


def test_update_order(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.patch(
        detail_url(lab_url, report),

        json=order_payload(
            expected_revision=report["revision"],

            test_name="Updated investigation",
            priority="urgent",
        ),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["test_name"] == (
        "Updated investigation"
    )

    assert result["priority"] == "urgent"

    assert result["revision"] != (
        report["revision"]
    )


def test_no_change_rejected(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.patch(
        detail_url(lab_url, report),

        json=order_payload(
            expected_revision=report["revision"],
        ),
    )

    assert response.status_code == 409


def test_stale_order_update(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    url = detail_url(
        lab_url,
        report,
    )

    first = clinical_client.patch(
        url,
        json=order_payload(
            expected_revision=report["revision"],
            priority="urgent",
        ),
    )

    assert first.status_code == 200

    second = clinical_client.patch(
        url,
        json=order_payload(
            expected_revision=report["revision"],
            priority="stat",
        ),
    )

    assert second.status_code == 409


# ==========================================
# Laboratory lifecycle
# ==========================================


def test_complete_full_lifecycle(
    clinical_client,
    clinical_context,
    lab_url,
):

    ordered = create_order(
        clinical_client,
        lab_url,
    )

    collected = transition(
        clinical_client,
        lab_url,
        ordered,
        "collect-sample",
    )

    assert collected["status"] == (
        "sample_collected"
    )

    assert collected[
        "sample_collected_at"
    ] is not None

    processing = transition(
        clinical_client,
        lab_url,
        collected,
        "process",
    )

    assert processing["status"] == (
        "processing"
    )

    completed = complete_report(
        clinical_client,
        lab_url,
        processing,
    )

    assert completed["status"] == "completed"
    assert completed["reported_at"] is not None

    assert completed["result_value"] == (
        "Demo result"
    )

    assert completed[
        "reviewed_by_doctor_name"
    ] == clinical_context["doctor"].full_name

    assert completed[
        "sample_collected_at"
    ] == collected["sample_collected_at"]


def test_investigation_without_sample(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
        {
            "test_name": "Fictional imaging",
        },
    )

    processing = transition(
        clinical_client,
        lab_url,
        report,
        "process",
    )

    completed = transition(
        clinical_client,
        lab_url,
        processing,
        "complete",
        findings="Fictional imaging findings",
    )

    assert completed["status"] == "completed"

    assert completed[
        "sample_collected_at"
    ] is None

    assert completed["result_value"] is None
    assert completed["result_flag"] is None


@pytest.mark.parametrize(
    "flag",
    [
        "normal",
        "abnormal",
        "critical",
        "not_applicable",
    ],
)
def test_result_flags(
    clinical_client,
    lab_url,
    flag,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    processing = transition(
        clinical_client,
        lab_url,
        report,
        "process",
    )

    completed = transition(
        clinical_client,
        lab_url,
        processing,
        "complete",

        result_value="Fictional result",
        result_flag=flag,
    )

    assert completed["result_flag"] == flag


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"result_value": ""},
        {"findings": " "},

        {"interpretation": "No actual result"},

        {"result_unit": "Demo unit"},

        {
            "findings": "Demo findings",
            "result_unit": "Demo unit",
        },

        {
            "result_value": "x" * 256,
        },

        {
            "result_value": "Demo",
            "result_unit": "x" * 51,
        },

        {
            "result_value": "Demo",
            "reference_range": "x" * 151,
        },

        {
            "result_value": "Demo",
            "result_flag": "invalid",
        },

        {
            "findings": "x" * 10001,
        },

        {
            "findings": "Demo",
            "reviewed_by_doctor_id": 999,
        },

        {
            "findings": "Demo",
            "reported_at": "2026-01-01",
        },
    ],
)
def test_invalid_completion(
    clinical_client,
    lab_url,
    fields,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    processing = transition(
        clinical_client,
        lab_url,
        report,
        "process",
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, processing)}/complete",

        json={
            "expected_revision":
                processing["revision"],

            **fields,
        },
    )

    assert response.status_code == 422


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
    lab_url,
    revision,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, report)}/process",

        json={
            "expected_revision": revision,
        },
    )

    assert response.status_code == 422


def test_stale_transition(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    collected = transition(
        clinical_client,
        lab_url,
        report,
        "collect-sample",
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, collected)}/process",

        json={
            "expected_revision":
                report["revision"],
        },
    )

    assert response.status_code == 409


def test_complete_before_processing_rejected(
    clinical_client,
    lab_url,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, report)}/complete",

        json={
            "expected_revision":
                report["revision"],

            "findings": "Demo findings",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "action",
    ["collect-sample", "process"],
)
def test_duplicate_transition(
    clinical_client,
    lab_url,
    action,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    updated = transition(
        clinical_client,
        lab_url,
        report,
        action,
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, updated)}/{action}",

        json={
            "expected_revision":
                updated["revision"],
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "state",
    [
        "sample_collected",
        "processing",
        "completed",
        "cancelled",
    ],
)
def test_non_ordered_report_cannot_be_edited(
    clinical_client,
    lab_url,
    state,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    if state == "sample_collected":

        report = transition(
            clinical_client,
            lab_url,
            report,
            "collect-sample",
        )

    elif state in {
        "processing",
        "completed",
    }:

        report = transition(
            clinical_client,
            lab_url,
            report,
            "process",
        )

        if state == "completed":

            report = complete_report(
                clinical_client,
                lab_url,
                report,
            )

    else:

        report = transition(
            clinical_client,
            lab_url,
            report,
            "cancel",

            cancellation_reason=
                "Fictional cancellation",
        )

    response = clinical_client.patch(
        detail_url(lab_url, report),

        json=order_payload(
            expected_revision=report["revision"],
            priority="stat",
        ),
    )

    assert response.status_code == 409


# ==========================================
# Cancellation
# ==========================================


@pytest.mark.parametrize(
    "state",
    [
        "ordered",
        "sample_collected",
        "processing",
    ],
)
def test_cancel_uncompleted_report(
    clinical_client,
    lab_url,
    state,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    if state == "sample_collected":

        report = transition(
            clinical_client,
            lab_url,
            report,
            "collect-sample",
        )

    elif state == "processing":

        report = transition(
            clinical_client,
            lab_url,
            report,
            "process",
        )

    cancelled = transition(
        clinical_client,
        lab_url,
        report,
        "cancel",

        cancellation_reason=
            "Fictional investigation cancelled",
    )

    assert cancelled["status"] == "cancelled"

    assert cancelled["cancelled_at"] is not None

    assert cancelled[
        "cancellation_reason"
    ] == "Fictional investigation cancelled"

    assert cancelled["reported_at"] is None

    assert cancelled[
        "sample_collected_at"
    ] == report["sample_collected_at"]


@pytest.mark.parametrize(
    "action",
    [
        "collect-sample",
        "process",
        "complete",
        "cancel",
    ],
)
def test_completed_report_is_locked(
    clinical_client,
    lab_url,
    action,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    processing = transition(
        clinical_client,
        lab_url,
        report,
        "process",
    )

    completed = complete_report(
        clinical_client,
        lab_url,
        processing,
    )

    payload = {
        "expected_revision":
            completed["revision"],
    }

    if action == "complete":

        payload["findings"] = (
            "Replacement findings"
        )

    elif action == "cancel":

        payload["cancellation_reason"] = (
            "Cancellation attempt"
        )

    response = clinical_client.post(
        f"{detail_url(lab_url, completed)}/{action}",
        json=payload,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "action",
    [
        "collect-sample",
        "process",
        "complete",
        "cancel",
    ],
)
def test_cancelled_report_is_locked(
    clinical_client,
    lab_url,
    action,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    cancelled = transition(
        clinical_client,
        lab_url,
        report,
        "cancel",

        cancellation_reason=
            "Fictional cancellation",
    )

    payload = {
        "expected_revision":
            cancelled["revision"],
    }

    if action == "complete":

        payload["findings"] = (
            "Replacement findings"
        )

    elif action == "cancel":

        payload["cancellation_reason"] = (
            "Duplicate cancellation"
        )

    response = clinical_client.post(
        f"{detail_url(lab_url, cancelled)}/{action}",
        json=payload,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "reason",
    [
        "",
        " ",
        "abc",
        "x" * 501,
        None,
    ],
)
def test_invalid_cancellation_reason(
    clinical_client,
    lab_url,
    reason,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.post(
        f"{detail_url(lab_url, report)}/cancel",

        json={
            "expected_revision":
                report["revision"],

            "cancellation_reason": reason,
        },
    )

    assert response.status_code == 422


# ==========================================
# Authorization
# ==========================================


@pytest.mark.parametrize(
    "operation",
    [
        "create",
        "update",
        "collect-sample",
        "process",
        "complete",
        "cancel",
    ],
)
def test_write_requires_csrf(
    clinical_client,
    lab_url,
    operation,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    url = detail_url(
        lab_url,
        report,
    )

    clinical_client.headers.pop(
        settings.CSRF_HEADER_NAME,
        None,
    )

    if operation == "create":

        response = clinical_client.post(
            lab_url,
            json=order_payload(),
        )

    elif operation == "update":

        response = clinical_client.patch(
            url,
            json=order_payload(
                expected_revision=
                    report["revision"],
            ),
        )

    else:

        payload = {
            "expected_revision":
                report["revision"],
        }

        if operation == "complete":

            payload["findings"] = (
                "Demo findings"
            )

        elif operation == "cancel":

            payload["cancellation_reason"] = (
                "Demo cancellation"
            )

        response = clinical_client.post(
            f"{url}/{operation}",
            json=payload,
        )

    assert response.status_code == 403


def test_missing_session(
    clinical_client,
    lab_url,
):

    clinical_client.cookies.clear()

    response = clinical_client.get(
        lab_url
    )

    assert response.status_code == 401


def test_revoked_grant(
    clinical_client,
    clinical_context,
    lab_url,
    db_session,
):

    grant = clinical_context["grant"]

    grant.revoked_at = utc_now()
    grant.revocation_reason = "Test revocation"

    db_session.commit()

    response = clinical_client.post(
        lab_url,
        json=order_payload(),
    )

    assert response.status_code == 403


def test_expired_grant(
    clinical_client,
    clinical_context,
    lab_url,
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
        lab_url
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
        number=905,
    )

    create_affiliation(
        db_session,
        doctor,
        clinical_context["hospital"],
    )

    visit = HospitalVisit(
        visit_code="TESTOTHERLABVISIT",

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
        f"{visit.visit_code}/lab-reports"
    )

    assert clinical_client.get(
        url
    ).status_code == 404

    assert clinical_client.post(
        url,
        json=order_payload(),
    ).status_code == 404


# ==========================================
# Visit lifecycle
# ==========================================


def mark_visit_completed(
    db_session,
    lab_url,
):

    visit_code = lab_url.split("/")[-2]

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


def test_completed_visit_rejects_new_order(
    clinical_client,
    lab_url,
    db_session,
):

    mark_visit_completed(
        db_session,
        lab_url,
    )

    response = clinical_client.post(
        lab_url,
        json=order_payload(),
    )

    assert response.status_code == 409


def test_result_after_visit_completion(
    clinical_client,
    lab_url,
    db_session,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    mark_visit_completed(
        db_session,
        lab_url,
    )

    collected = transition(
        clinical_client,
        lab_url,
        report,
        "collect-sample",
    )

    processing = transition(
        clinical_client,
        lab_url,
        collected,
        "process",
    )

    completed = complete_report(
        clinical_client,
        lab_url,
        processing,
    )

    assert completed["status"] == "completed"


def test_cancel_after_visit_completion(
    clinical_client,
    lab_url,
    db_session,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    mark_visit_completed(
        db_session,
        lab_url,
    )

    cancelled = transition(
        clinical_client,
        lab_url,
        report,
        "cancel",

        cancellation_reason=
            "Investigation no longer required",
    )

    assert cancelled["status"] == "cancelled"


def test_cancelled_visit_rejects_order(
    clinical_client,
    lab_url,
):

    visit_url = lab_url.rsplit(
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
        lab_url,
        json=order_payload(),
    )

    assert response.status_code == 409


def test_order_prevents_visit_cancellation(
    clinical_client,
    lab_url,
):

    create_order(
        clinical_client,
        lab_url,
    )

    visit_url = lab_url.rsplit(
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


# ==========================================
# Audit and transaction integrity
# ==========================================


def test_lifecycle_audit(
    clinical_client,
    clinical_context,
    lab_url,
    db_session,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    collected = transition(
        clinical_client,
        lab_url,
        report,
        "collect-sample",
    )

    processing = transition(
        clinical_client,
        lab_url,
        collected,
        "process",
    )

    complete_report(
        clinical_client,
        lab_url,
        processing,
    )

    record = get_db_report(
        db_session,
        report["report_code"],
    )

    audits = list(
        db_session.scalars(
            select(AuditLog).where(
                AuditLog.resource_type
                == "lab_report",

                AuditLog.resource_id
                == record.id,
            )
        ).all()
    )

    assert {
        audit.action
        for audit in audits
    } >= {
        "lab_report_ordered",
        "lab_sample_collected",
        "lab_report_processing",
        "lab_report_completed",
    }

    for audit in audits:

        assert audit.actor_doctor_id == (
            clinical_context["doctor"].id
        )

        assert audit.target_patient_id == (
            clinical_context["patient"].id
        )

        assert audit.access_grant_id == (
            clinical_context["grant"].id
        )


def test_creation_audit_failure_rolls_back(
    clinical_client,
    lab_url,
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
            lab_url,
            json=order_payload(),
        )

    assert db_session.scalar(
        select(func.count(LabReport.id))
    ) == 0


def test_completion_audit_failure_rolls_back(
    clinical_client,
    lab_url,
    db_session,
    monkeypatch,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    processing = transition(
        clinical_client,
        lab_url,
        report,
        "process",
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
            f"{detail_url(lab_url, processing)}/complete",

            json={
                "expected_revision":
                    processing["revision"],

                "findings": "Failed result",
            },
        )

    record = get_db_report(
        db_session,
        report["report_code"],
    )

    assert record.status == "processing"
    assert record.reported_at is None
    assert record.findings is None

    assert record.reviewed_by_doctor_id is None


@pytest.mark.parametrize(
    "method",
    ["DELETE", "PUT"],
)
def test_destructive_methods_unavailable(
    clinical_client,
    lab_url,
    method,
):

    report = create_order(
        clinical_client,
        lab_url,
    )

    response = clinical_client.request(
        method,
        detail_url(lab_url, report),
    )

    assert response.status_code == 405
