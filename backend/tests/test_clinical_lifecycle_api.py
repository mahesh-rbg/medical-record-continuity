
import pytest

from sqlalchemy import select, func

from app.models import (
    AuditLog,
    HospitalVisit,
    Prescription,
    PrescriptionItem,
    LabReport,
    MedicalRecord,
    RecordVersion,
)

from tests.test_clinical_visit_api import (
    clinical_context,
    clinical_client,
    base_url,
)

from tests.test_clinical_finalization_api import (
    consultation,
    draft_record,
    finalize,
)

from tests.test_clinical_prescription_api import (
    payload as prescription_payload,
    medicine,
    create_prescription,
    issue_prescription,
    cancel_prescription,
    detail_url as prescription_detail_url,
)

from tests.test_clinical_lab_api import (
    order_payload,
    create_order,
    transition,
    complete_report,
    detail_url as lab_detail_url,
)


# ==========================================
# Shared fixtures and helpers
# ==========================================


@pytest.fixture
def prescription_endpoint(consultation):

    return f"{consultation}/prescriptions"


@pytest.fixture
def lab_endpoint(consultation):

    return f"{consultation}/lab-reports"


def assert_success(response, expected=200):

    assert response.status_code == expected, (
        response.text
    )

    return response.json()


def finalize_record(client, record_url):

    result = assert_success(
        finalize(client, record_url)
    )

    assert result["status"] == "finalized"
    assert result["version_number"] == 2

    return result


def prepare_record_status(
    client,
    record_url,
    target_status,
):

    result = finalize_record(
        client,
        record_url,
    )

    if target_status == "amended":

        result = assert_success(
            client.post(
                f"{record_url}/amend",
                json={
                    "expected_version":
                        result["version_number"],
                    "change_reason":
                        "Fictional documentation correction",
                    "clinical_notes":
                        "Updated fictional clinical notes",
                },
            )
        )

        assert result["version_number"] == 3

    assert result["status"] == target_status

    return result


def complete_consultation(
    client,
    consultation_url,
):

    result = assert_success(
        client.post(
            f"{consultation_url}/complete"
        )
    )

    assert result["status"] == "completed"

    return result


def count_rows(db, model):

    return db.scalar(
        select(func.count()).select_from(model)
    )


def successful_audit_count(db):

    return db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.outcome == "success")
    )


def assert_rejected_without_changes(
    db,
    operation,
):

    models = (
        HospitalVisit,
        MedicalRecord,
        RecordVersion,
        Prescription,
        PrescriptionItem,
        LabReport,
    )

    before = {
        model.__name__: count_rows(db, model)
        for model in models
    }

    audit_before = successful_audit_count(db)

    response = operation()

    assert response.status_code == 409, (
        response.text
    )

    db.expire_all()

    after = {
        model.__name__: count_rows(db, model)
        for model in models
    }

    assert after == before

    assert successful_audit_count(db) == (
        audit_before
    )

    return response


# ==========================================
# Prescription creation restrictions
# ==========================================


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
def test_closed_record_rejects_prescription_creation(
    clinical_client,
    draft_record,
    prescription_endpoint,
    consultation,
    db_session,
    record_status,
):

    original_record = prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    visit = assert_success(
        clinical_client.get(consultation)
    )

    assert visit["status"] == "in_progress"

    assert_rejected_without_changes(
        db_session,
        lambda: clinical_client.post(
            prescription_endpoint,
            json=prescription_payload(),
        ),
    )

    prescriptions = assert_success(
        clinical_client.get(
            prescription_endpoint
        )
    )

    assert prescriptions == []

    current_record = assert_success(
        clinical_client.get(draft_record)
    )

    assert current_record == original_record


# ==========================================
# Defensive tests for inconsistent drafts
# ==========================================


def create_inconsistent_draft(
    client,
    prescription_url,
    record_url,
    db,
    record_status,
):

    # Create a legitimate issued prescription.
    draft = create_prescription(
        client,
        prescription_url,
    )

    issued = issue_prescription(
        client,
        prescription_url,
        draft,
    )

    # Finalization is legitimate at this point.
    prepare_record_status(
        client,
        record_url,
        record_status,
    )

    # Deliberately construct inconsistent test data.
    # This must never be used in production code.
    prescription = db.scalar(
        select(Prescription).where(
            Prescription.prescription_code
            == issued["prescription_code"]
        )
    )

    assert prescription is not None

    prescription.status = "draft"
    prescription.issued_at = None

    db.commit()
    db.expire_all()

    url = prescription_detail_url(
        prescription_url,
        issued,
    )

    result = assert_success(
        client.get(url)
    )

    assert result["status"] == "draft"
    assert result["issued_at"] is None

    return result


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
@pytest.mark.parametrize(
    "operation",
    ["update", "issue"],
)
def test_closed_record_rejects_draft_mutation(
    clinical_client,
    draft_record,
    prescription_endpoint,
    consultation,
    db_session,
    record_status,
    operation,
):

    original = create_inconsistent_draft(
        clinical_client,
        prescription_endpoint,
        draft_record,
        db_session,
        record_status,
    )

    url = prescription_detail_url(
        prescription_endpoint,
        original,
    )

    visit = assert_success(
        clinical_client.get(consultation)
    )

    assert visit["status"] == "in_progress"

    if operation == "update":

        assert_rejected_without_changes(
            db_session,
            lambda: clinical_client.patch(
                url,
                json=prescription_payload(
                    expected_revision=(
                        original["revision"]
                    ),
                    general_instructions=(
                        "Forbidden fictional update"
                    ),
                    items=[
                        medicine(
                            medicine_name=(
                                "Forbidden replacement"
                            )
                        )
                    ],
                ),
            ),
        )

    else:

        assert_rejected_without_changes(
            db_session,
            lambda: clinical_client.post(
                f"{url}/issue",
                json={
                    "expected_revision":
                        original["revision"],
                },
            ),
        )

    current = assert_success(
        clinical_client.get(url)
    )

    assert current == original
    assert current["status"] == "draft"
    assert current["issued_at"] is None

    record = assert_success(
        clinical_client.get(draft_record)
    )

    assert record["status"] == record_status


# ==========================================
# Laboratory creation and editing
# ==========================================


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
def test_closed_record_rejects_new_lab_order(
    clinical_client,
    draft_record,
    lab_endpoint,
    consultation,
    db_session,
    record_status,
):

    original_record = prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    visit = assert_success(
        clinical_client.get(consultation)
    )

    assert visit["status"] == "in_progress"

    assert_rejected_without_changes(
        db_session,
        lambda: clinical_client.post(
            lab_endpoint,
            json=order_payload(),
        ),
    )

    reports = assert_success(
        clinical_client.get(lab_endpoint)
    )

    assert reports == []

    current_record = assert_success(
        clinical_client.get(draft_record)
    )

    assert current_record == original_record


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
def test_closed_record_rejects_lab_order_edit(
    clinical_client,
    draft_record,
    lab_endpoint,
    consultation,
    db_session,
    record_status,
):

    original = create_order(
        clinical_client,
        lab_endpoint,
    )

    prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    visit = assert_success(
        clinical_client.get(consultation)
    )

    assert visit["status"] == "in_progress"

    url = lab_detail_url(
        lab_endpoint,
        original,
    )

    assert_rejected_without_changes(
        db_session,
        lambda: clinical_client.patch(
            url,
            json=order_payload(
                expected_revision=(
                    original["revision"]
                ),
                test_name=(
                    "Forbidden investigation change"
                ),
                priority="urgent",
            ),
        ),
    )

    current = assert_success(
        clinical_client.get(url)
    )

    assert current == original
    assert current["status"] == "ordered"


# ==========================================
# Permitted prescription cancellation
# ==========================================


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
@pytest.mark.parametrize(
    "visit_completed",
    [False, True],
)
def test_issued_prescription_can_be_cancelled(
    clinical_client,
    draft_record,
    prescription_endpoint,
    consultation,
    record_status,
    visit_completed,
):

    draft = create_prescription(
        clinical_client,
        prescription_endpoint,
    )

    issued = issue_prescription(
        clinical_client,
        prescription_endpoint,
        draft,
    )

    original_record = prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    if visit_completed:

        complete_consultation(
            clinical_client,
            consultation,
        )

    cancelled = cancel_prescription(
        clinical_client,
        prescription_endpoint,
        issued,
    )

    assert cancelled["status"] == "cancelled"
    assert cancelled["cancelled_at"] is not None

    assert cancelled["issued_at"] == (
        issued["issued_at"]
    )

    assert cancelled["items"] == issued["items"]

    assert cancelled["revision"] != (
        issued["revision"]
    )

    persisted = assert_success(
        clinical_client.get(
            prescription_detail_url(
                prescription_endpoint,
                cancelled,
            )
        )
    )

    assert persisted == cancelled

    current_record = assert_success(
        clinical_client.get(draft_record)
    )

    assert current_record == original_record


# ==========================================
# Permitted laboratory transitions
# ==========================================


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
@pytest.mark.parametrize(
    "visit_completed",
    [False, True],
)
def test_existing_lab_order_can_be_completed(
    clinical_client,
    draft_record,
    lab_endpoint,
    consultation,
    record_status,
    visit_completed,
):

    ordered = create_order(
        clinical_client,
        lab_endpoint,
    )

    original_record = prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    if visit_completed:

        complete_consultation(
            clinical_client,
            consultation,
        )

    collected = transition(
        clinical_client,
        lab_endpoint,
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
        lab_endpoint,
        collected,
        "process",
    )

    assert processing["status"] == "processing"

    completed = complete_report(
        clinical_client,
        lab_endpoint,
        processing,
    )

    assert completed["status"] == "completed"
    assert completed["reported_at"] is not None

    assert completed["result_value"] == (
        "Demo result"
    )

    assert completed["findings"] == (
        "Fictional findings"
    )

    persisted = assert_success(
        clinical_client.get(
            lab_detail_url(
                lab_endpoint,
                completed,
            )
        )
    )

    assert persisted == completed

    current_record = assert_success(
        clinical_client.get(draft_record)
    )

    assert current_record == original_record


@pytest.mark.parametrize(
    "record_status",
    ["finalized", "amended"],
)
@pytest.mark.parametrize(
    "visit_completed",
    [False, True],
)
def test_unfinished_lab_order_can_be_cancelled(
    clinical_client,
    draft_record,
    lab_endpoint,
    consultation,
    record_status,
    visit_completed,
):

    ordered = create_order(
        clinical_client,
        lab_endpoint,
    )

    original_record = prepare_record_status(
        clinical_client,
        draft_record,
        record_status,
    )

    if visit_completed:

        complete_consultation(
            clinical_client,
            consultation,
        )

    cancelled = transition(
        clinical_client,
        lab_endpoint,
        ordered,
        "cancel",
        cancellation_reason=(
            "Fictional investigation no longer required"
        ),
    )

    assert cancelled["status"] == "cancelled"
    assert cancelled["cancelled_at"] is not None
    assert cancelled["reported_at"] is None

    persisted = assert_success(
        clinical_client.get(
            lab_detail_url(
                lab_endpoint,
                cancelled,
            )
        )
    )

    assert persisted == cancelled

    current_record = assert_success(
        clinical_client.get(draft_record)
    )

    assert current_record == original_record


# ==========================================
# Finalization prerequisite
# ==========================================


def test_draft_prescription_blocks_finalization(
    clinical_client,
    draft_record,
    prescription_endpoint,
    db_session,
):

    original = create_prescription(
        clinical_client,
        prescription_endpoint,
    )

    assert_rejected_without_changes(
        db_session,
        lambda: finalize(
            clinical_client,
            draft_record,
        ),
    )

    record = assert_success(
        clinical_client.get(draft_record)
    )

    assert record["status"] == "draft"
    assert record["version_number"] == 1

    current = assert_success(
        clinical_client.get(
            prescription_detail_url(
                prescription_endpoint,
                original,
            )
        )
    )

    assert current == original

    # Once issued, finalization should succeed.
    issue_prescription(
        clinical_client,
        prescription_endpoint,
        original,
    )

    finalized = finalize_record(
        clinical_client,
        draft_record,
    )

    assert finalized["status"] == "finalized"
