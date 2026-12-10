from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.models.hospital_visit import HospitalVisit
from app.models.vital_sign import VitalSign
from app.models.medical_record import MedicalRecord
from app.models.patient_allergy import PatientAllergy

from tests.test_identity_models import (
    create_patient,
    create_doctor,
    create_hospital,
    create_affiliation,
)

from tests.test_authentication_models import (
    utc_now,
    save,
    assert_rejected,
)


# ==================================================
# TEST DATA HELPERS
# ==================================================


@pytest.fixture
def clinical_context(db_session: DBSession):
    patient = create_patient(db_session)
    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    create_affiliation(db_session, doctor, hospital)

    return {
        "patient": patient,
        "doctor": doctor,
        "hospital": hospital,
    }


def build_visit(context, number=1, **overrides):
    values = {
        "visit_code": f"TESTVIS{number:06d}",
        "patient_id": context["patient"].id,
        "doctor_id": context["doctor"].id,
        "hospital_id": context["hospital"].id,
        "visit_date": utc_now(),
        "visit_type": "outpatient",
        "chief_complaint": "Fictional headache",
        "status": "in_progress",
    }

    values.update(overrides)

    return HospitalVisit(**values)


def create_visit(db, context, number=1, **overrides):
    return save(
        db,
        build_visit(context, number, **overrides),
    )


@pytest.fixture
def clinical_visit(db_session, clinical_context):
    return create_visit(
        db_session,
        clinical_context,
    )


def build_vitals(visit, **overrides):
    values = {
        "visit_id": visit.id,
        "measured_by_doctor_id": visit.doctor_id,
        "measured_at": utc_now(),
        "height_cm": Decimal("175.00"),
        "weight_kg": Decimal("70.00"),
        "temperature_c": Decimal("36.80"),
        "systolic_bp": 120,
        "diastolic_bp": 80,
        "pulse_rate": 72,
        "spo2_percent": Decimal("98.00"),
        "respiratory_rate": 16,
        "blood_glucose_mg_dl": Decimal("95.00"),
        "pain_score": 2,
        "notes": "Fictional test measurements",
    }

    values.update(overrides)

    return VitalSign(**values)


def build_record(visit, number=1, **overrides):
    values = {
        "record_code": f"TESTREC{number:06d}",
        "visit_id": visit.id,
        "symptoms": "Fictional headache",
        "symptom_duration": "Two days",
        "medical_history": "Fictional medical history",
        "physical_examination": "Test examination",
        "provisional_diagnosis": "Test diagnosis",
        "treatment_plan": "Fictional treatment plan",
        "clinical_notes": "Created for database testing",
        "status": "draft",
        "version_number": 1,
        "is_archived": False,
    }

    values.update(overrides)

    return MedicalRecord(**values)


def build_allergy(context, **overrides):
    values = {
        "patient_id": context["patient"].id,
        "recorded_by_doctor_id": context["doctor"].id,
        "allergen": "Penicillin",
        "allergy_type": "medication",
        "reaction": "Fictional skin rash",
        "severity": "moderate",
        "status": "active",
        "notes": "Fictional allergy information",
    }

    values.update(overrides)

    return PatientAllergy(**values)


# ==================================================
# HOSPITAL VISIT TESTS — 7 TESTS
# ==================================================


def test_create_hospital_visit(
    db_session,
    clinical_context,
):
    visit = create_visit(
        db_session,
        clinical_context,
    )

    assert visit.id is not None
    assert visit.visit_code == "TESTVIS000001"
    assert visit.status == "in_progress"
    assert visit.visit_type == "outpatient"

    assert visit.patient_id == clinical_context["patient"].id
    assert visit.doctor_id == clinical_context["doctor"].id
    assert visit.hospital_id == clinical_context["hospital"].id


def test_retrieve_patient_visits(
    db_session,
    clinical_context,
):
    create_visit(db_session, clinical_context, number=1)
    create_visit(db_session, clinical_context, number=2)

    visits = db_session.execute(
        select(HospitalVisit).where(
            HospitalVisit.patient_id
            == clinical_context["patient"].id
        )
    ).scalars().all()

    assert len(visits) == 2


def test_duplicate_visit_code(
    db_session,
    clinical_context,
):
    create_visit(db_session, clinical_context)

    duplicate = build_visit(clinical_context)

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_hospital_visits_visit_code",
    )


def test_complete_hospital_visit(
    db_session,
    clinical_visit,
):
    clinical_visit.status = "completed"
    clinical_visit.completed_at = (
        clinical_visit.visit_date
        + timedelta(minutes=30)
    )

    db_session.flush()
    db_session.refresh(clinical_visit)

    assert clinical_visit.status == "completed"
    assert clinical_visit.completed_at is not None


def test_cancel_hospital_visit(
    db_session,
    clinical_visit,
):
    clinical_visit.status = "cancelled"
    clinical_visit.cancellation_reason = (
        "Fictional cancellation reason"
    )

    db_session.flush()
    db_session.refresh(clinical_visit)

    assert clinical_visit.status == "cancelled"
    assert clinical_visit.cancellation_reason is not None


def test_invalid_visit_patient(
    db_session,
    clinical_context,
):
    visit = build_visit(
        clinical_context,
        patient_id=-1,
    )

    assert_rejected(
        db_session,
        visit,
        1452,
        "fk_hospital_visits_patient_id_patients",
    )


def test_visit_without_doctor_hospital_affiliation(
    db_session,
    clinical_context,
):
    another_hospital = create_hospital(
        db_session,
        number=2,
    )

    visit = build_visit(
        clinical_context,
        hospital_id=another_hospital.id,
    )

    # Both doctor and hospital exist, but the
    # doctor is not affiliated with this hospital.

    from sqlalchemy.exc import IntegrityError

    db_session.add(visit)

    try:
        with pytest.raises(IntegrityError) as error:
            db_session.flush()

        assert error.value.orig.args[0] == 1452
        assert "doctor_hospitals" in str(error.value.orig)

    finally:
        db_session.rollback()


# ==================================================
# VITAL SIGN TESTS — 13 TESTS
# ==================================================


def test_create_vital_signs(
    db_session,
    clinical_visit,
):
    vitals = save(
        db_session,
        build_vitals(clinical_visit),
    )

    db_session.refresh(vitals)

    assert vitals.id is not None
    assert vitals.height_cm == Decimal("175.00")
    assert vitals.weight_kg == Decimal("70.00")
    assert vitals.systolic_bp == 120
    assert vitals.diastolic_bp == 80
    assert vitals.pulse_rate == 72
    assert vitals.spo2_percent == Decimal("98.00")


def test_bmi_calculation(
    db_session,
    clinical_visit,
):
    vitals = save(
        db_session,
        build_vitals(clinical_visit),
    )

    assert float(vitals.bmi) == pytest.approx(
        22.86,
        abs=0.01,
    )


def test_missing_vital_measurements(
    db_session,
    clinical_visit,
):
    vitals = save(
        db_session,
        build_vitals(
            clinical_visit,
            height_cm=None,
            weight_kg=None,
            temperature_c=None,
            systolic_bp=None,
            diastolic_bp=None,
            pulse_rate=None,
            spo2_percent=None,
            respiratory_rate=None,
            blood_glucose_mg_dl=None,
            pain_score=None,
            notes="Measurements not taken",
        ),
    )

    db_session.refresh(vitals)

    assert vitals.height_cm is None
    assert vitals.weight_kg is None
    assert vitals.temperature_c is None
    assert vitals.bmi is None


def test_multiple_vital_measurements(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_vitals(clinical_visit),
    )

    save(
        db_session,
        build_vitals(
            clinical_visit,
            measured_at=utc_now() + timedelta(minutes=15),
            pulse_rate=75,
        ),
    )

    measurements = db_session.execute(
        select(VitalSign).where(
            VitalSign.visit_id == clinical_visit.id
        )
    ).scalars().all()

    assert len(measurements) == 2


@pytest.mark.parametrize(
    "field,value,constraint",
    [
        (
            "height_cm",
            Decimal("0.00"),
            "ck_vital_signs_valid_height",
        ),
        (
            "weight_kg",
            Decimal("-5.00"),
            "ck_vital_signs_valid_weight",
        ),
        (
            "systolic_bp",
            0,
            "ck_vital_signs_valid_systolic_bp",
        ),
        (
            "diastolic_bp",
            -1,
            "ck_vital_signs_valid_diastolic_bp",
        ),
        (
            "pulse_rate",
            -1,
            "ck_vital_signs_valid_pulse_rate",
        ),
        (
            "spo2_percent",
            Decimal("101.00"),
            "ck_vital_signs_valid_spo2",
        ),
        (
            "respiratory_rate",
            -1,
            "ck_vital_signs_valid_respiratory_rate",
        ),
        (
            "blood_glucose_mg_dl",
            Decimal("-1.00"),
            "ck_vital_signs_valid_blood_glucose",
        ),
        (
            "pain_score",
            11,
            "ck_vital_signs_valid_pain_score",
        ),
    ],
)
def test_invalid_vital_measurement(
    db_session,
    clinical_visit,
    field,
    value,
    constraint,
):
    vitals = build_vitals(
        clinical_visit,
        **{field: value},
    )

    assert_rejected(
        db_session,
        vitals,
        3819,
        constraint,
    )


# ==================================================
# MEDICAL RECORD TESTS — 7 TESTS
# ==================================================


def test_create_medical_record(
    db_session,
    clinical_visit,
):
    record = save(
        db_session,
        build_record(clinical_visit),
    )

    assert record.id is not None
    assert record.visit_id == clinical_visit.id
    assert record.status == "draft"
    assert record.version_number == 1
    assert record.is_archived is False


def test_retrieve_medical_record(
    db_session,
    clinical_visit,
):
    record = save(
        db_session,
        build_record(clinical_visit),
    )

    result = db_session.execute(
        select(MedicalRecord).where(
            MedicalRecord.visit_id == clinical_visit.id
        )
    ).scalar_one()

    assert result.id == record.id
    assert result.symptoms == "Fictional headache"


def test_update_draft_medical_record(
    db_session,
    clinical_visit,
):
    record = save(
        db_session,
        build_record(clinical_visit),
    )

    record.clinical_notes = "Updated fictional notes"
    record.treatment_plan = "Updated fictional plan"

    db_session.flush()
    db_session.refresh(record)

    assert record.clinical_notes == "Updated fictional notes"
    assert record.treatment_plan == "Updated fictional plan"


def test_duplicate_record_for_same_visit(
    db_session,
    clinical_visit,
):
    save(
        db_session,
        build_record(clinical_visit, number=1),
    )

    duplicate = build_record(
        clinical_visit,
        number=2,
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_medical_records_visit_id",
    )


def test_duplicate_medical_record_code(
    db_session,
    clinical_context,
):
    first_visit = create_visit(
        db_session,
        clinical_context,
        number=1,
    )

    second_visit = create_visit(
        db_session,
        clinical_context,
        number=2,
    )

    save(
        db_session,
        build_record(first_visit, number=1),
    )

    duplicate = build_record(
        second_visit,
        number=1,
    )

    assert_rejected(
        db_session,
        duplicate,
        1062,
        "uq_medical_records_record_code",
    )


def test_finalize_medical_record(
    db_session,
    clinical_visit,
):
    record = save(
        db_session,
        build_record(clinical_visit),
    )

    record.final_diagnosis = "Fictional final diagnosis"
    record.status = "finalized"
    record.finalized_at = utc_now()
    record.finalized_by_doctor_id = clinical_visit.doctor_id

    db_session.flush()
    db_session.refresh(record)

    assert record.status == "finalized"
    assert record.finalized_at is not None

    assert (
        record.finalized_by_doctor_id
        == clinical_visit.doctor_id
    )


def test_archive_medical_record(
    db_session,
    clinical_visit,
):
    record = save(
        db_session,
        build_record(clinical_visit),
    )

    record.is_archived = True
    record.archived_at = utc_now()

    db_session.flush()
    db_session.refresh(record)

    assert record.is_archived is True
    assert record.archived_at is not None

    # Archiving must preserve the database record.
    assert db_session.get(MedicalRecord, record.id) is not None


# ==================================================
# PATIENT ALLERGY TESTS — 7 TESTS
# ==================================================


def test_create_patient_allergy(
    db_session,
    clinical_context,
):
    allergy = save(
        db_session,
        build_allergy(clinical_context),
    )

    assert allergy.id is not None
    assert allergy.allergen == "Penicillin"
    assert allergy.allergy_type == "medication"
    assert allergy.severity == "moderate"
    assert allergy.status == "active"


def test_allergy_associated_with_visit(
    db_session,
    clinical_context,
    clinical_visit,
):
    allergy = save(
        db_session,
        build_allergy(
            clinical_context,
            source_visit_id=clinical_visit.id,
        ),
    )

    assert allergy.source_visit_id == clinical_visit.id
    assert allergy.patient_id == clinical_visit.patient_id


def test_update_allergy_status(
    db_session,
    clinical_context,
):
    allergy = save(
        db_session,
        build_allergy(clinical_context),
    )

    allergy.status = "inactive"

    db_session.flush()
    db_session.refresh(allergy)

    assert allergy.status == "inactive"


@pytest.mark.parametrize(
    "field,value,constraint",
    [
        (
            "allergy_type",
            "invalid_type",
            "ck_patient_allergies_valid_allergy_type",
        ),
        (
            "severity",
            "invalid_severity",
            "ck_patient_allergies_valid_severity",
        ),
        (
            "status",
            "invalid_status",
            "ck_patient_allergies_valid_allergy_status",
        ),
    ],
)
def test_invalid_allergy_value(
    db_session,
    clinical_context,
    field,
    value,
    constraint,
):
    allergy = build_allergy(
        clinical_context,
        **{field: value},
    )

    assert_rejected(
        db_session,
        allergy,
        3819,
        constraint,
    )


def test_invalid_allergy_patient(
    db_session,
    clinical_context,
):
    allergy = build_allergy(
        clinical_context,
        patient_id=-1,
    )

    assert_rejected(
        db_session,
        allergy,
        1452,
        "fk_patient_allergies_patient_id_patients",
    )