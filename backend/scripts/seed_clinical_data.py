
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select, text

from app.core.config import settings
from app.database.session import SessionLocal
from app.database.mixins import utc_now

from app.models import (
    Patient,
    Doctor,
    Hospital,
    DoctorHospital,
    HospitalVisit,
    MedicalRecord,
    VitalSign,
    Prescription,
    PrescriptionItem,
    LabReport,
    Appointment,
    Referral,
    FollowUp,
    PatientAllergy,
)


from app.services.record_version_service import (
    create_record_version,
)

SEED_PREFIX = "DEMOCL"


# -----------------------------------------
# Environment protection
# -----------------------------------------

def verify_environment(db):

    if (
        settings.APP_ENV != "development"
        or settings.DB_NAME != "medical_record_continuity"
        or settings.DB_USER != "medical_app"
        or settings.DB_HOST not in (
            "localhost",
            "127.0.0.1",
        )
        or not settings.OTP_SIMULATION_ENABLED
    ):
        raise RuntimeError(
            "Clinical seeding is permitted only "
            "in the local development environment."
        )

    database_name = db.scalar(
        text("SELECT DATABASE()")
    )

    if database_name != "medical_record_continuity":
        raise RuntimeError(
            "Unexpected database connection."
        )


# -----------------------------------------
# Database utilities
# -----------------------------------------

def require_record(db, model, **filters):

    statement = select(model).filter_by(
        **filters
    )

    instance = db.scalar(statement)

    if instance is None:
        raise RuntimeError(
            f"Missing required {model.__name__}: "
            f"{filters}"
        )

    return instance


def save(db, model, **values):

    instance = model(**values)

    db.add(instance)
    db.flush()

    return instance


def decimal(value):
    return Decimal(str(value))


def code(category, number):
    return f"{SEED_PREFIX}{category}{number:04d}"


# -----------------------------------------
# Existing fictional identities
# -----------------------------------------

def load_identities(db):

    patients = [
        require_record(
            db,
            Patient,
            patient_code=f"PAT{i:06d}",
            dummy_aadhaar=f"{i:012d}",
            is_active=True,
        )
        for i in range(1, 6)
    ]

    doctors = [
        require_record(
            db,
            Doctor,
            doctor_code=f"DOC{i:06d}",
            is_active=True,
            is_verified=True,
        )
        for i in range(1, 6)
    ]

    hospitals = [
        require_record(
            db,
            Hospital,
            hospital_code=f"HOS{i:06d}",
            is_active=True,
        )
        for i in range(1, 4)
    ]

    # Verify all required doctor affiliations.

    affiliations = [
        (0, 0),
        (0, 2),
        (1, 1),
        (2, 0),
        (3, 1),
        (4, 2),
    ]

    for doctor_index, hospital_index in affiliations:

        require_record(
            db,
            DoctorHospital,
            doctor_id=doctors[doctor_index].id,
            hospital_id=hospitals[hospital_index].id,
            is_active=True,
        )

    return patients, doctors, hospitals


# -----------------------------------------
# Clinical scenarios
# -----------------------------------------

SCENARIOS = [
    {
        "complaint": "Intermittent headache and fatigue",
        "diagnosis": "Elevated blood pressure under review",
        "test": "Complete Blood Count",
        "category": "Hematology",
        "result": "Within reference range",
        "unit": None,
        "reference": "Laboratory reference ranges",
        "specialization": "Cardiology",
    },
    {
        "complaint": "Intermittent knee discomfort",
        "diagnosis": "Mechanical knee pain",
        "test": "C-Reactive Protein",
        "category": "Biochemistry",
        "result": "2.1",
        "unit": "mg/L",
        "reference": "0 - 5",
        "specialization": "Orthopedics",
    },
    {
        "complaint": "Fatigue and increased thirst",
        "diagnosis": "Blood glucose monitoring",
        "test": "Fasting Blood Glucose",
        "category": "Biochemistry",
        "result": "96",
        "unit": "mg/dL",
        "reference": "70 - 99",
        "specialization": "General Medicine",
    },
    {
        "complaint": "Recurrent headache",
        "diagnosis": "Recurrent headache under evaluation",
        "test": "Complete Blood Count",
        "category": "Hematology",
        "result": "Within reference range",
        "unit": None,
        "reference": "Laboratory reference ranges",
        "specialization": "Neurology",
    },
    {
        "complaint": "General weakness",
        "diagnosis": "General health assessment",
        "test": "Hemoglobin",
        "category": "Hematology",
        "result": "13.5",
        "unit": "g/dL",
        "reference": "Demo laboratory reference",
        "specialization": "General Medicine",
    },
]


# Doctor and hospital indexes for each visit.

VISIT_LOCATIONS = [
    [(0, 0), (1, 1), (4, 2)],
    [(0, 0), (2, 0), (4, 2)],
    [(4, 2), (0, 2), (0, 0)],
    [(0, 0), (3, 1), (3, 1)],
    [(4, 2), (0, 2), (0, 0)],
]


# -----------------------------------------
# Main clinical data generation
# -----------------------------------------

def seed_clinical_data(
    db,
    patients,
    doctors,
    hospitals,
):

    now = utc_now().replace(microsecond=0)

    counts = {
        "hospital_visits": 0,
        "medical_records": 0,
        "record_versions": 0,
        "vital_signs": 0,
        "prescriptions": 0,
        "prescription_items": 0,
        "lab_reports": 0,
        "appointments": 0,
        "referrals": 0,
        "follow_ups": 0,
        "patient_allergies": 0,
    }

    visits_by_patient = []

    visit_number = 0
    prescription_number = 0

    # -------------------------------------
    # Visits, records, vitals and laboratory
    # -------------------------------------

    for patient_index, patient in enumerate(
        patients
    ):

        scenario = SCENARIOS[patient_index]

        patient_visits = []

        for visit_index in range(3):

            visit_number += 1

            doctor_index, hospital_index = (
                VISIT_LOCATIONS[patient_index][visit_index]
            )

            doctor = doctors[doctor_index]
            hospital = hospitals[hospital_index]

            visit_date = now - timedelta(
                days=[90, 45, 10][visit_index]
                + patient_index
            )

            visit = save(
                db,
                HospitalVisit,
                visit_code=code("VIS", visit_number),
                patient_id=patient.id,
                doctor_id=doctor.id,
                hospital_id=hospital.id,
                visit_date=visit_date,
                visit_type=(
                    "outpatient"
                    if visit_index == 0
                    else "follow_up"
                ),
                chief_complaint=scenario["complaint"],
                status="completed",
                completed_at=visit_date + timedelta(
                    hours=2
                ),
            )

            patient_visits.append(visit)

            counts["hospital_visits"] += 1

            record = save(
                db,
                MedicalRecord,
                record_code=code("REC", visit_number),
                visit_id=visit.id,
                symptoms=scenario["complaint"],
                symptom_duration="Intermittent symptoms",
                medical_history=(
                    "Fictional academic demonstration."
                    if visit_index == 0
                    else "Previous hospital records reviewed."
                ),
                allergy_summary=(
                    "See recorded patient allergies."
                ),
                current_medications=(
                    "See fictional prescription history."
                ),
                physical_examination=(
                    "Demonstration examination recorded."
                ),
                provisional_diagnosis=(
                    scenario["diagnosis"]
                ),
                final_diagnosis=scenario["diagnosis"],
                treatment_plan=(
                    "Review recorded investigations "
                    "and arrange appropriate follow-up."
                ),
                clinical_notes=(
                    "Synthetic clinical record. "
                    "Not intended for real medical use."
                ),
                patient_instructions=(
                    "Attend the recommended review."
                ),
                status="finalized",
                version_number=1,
                finalized_at=visit.completed_at,
                finalized_by_doctor_id=doctor.id,
                is_archived=False,
            )

            db.refresh(record)

            create_record_version(
                db,
                record=record,
                doctor_id=doctor.id,
                change_type="created",
                change_reason="Initial fictional seed baseline",
            )

            counts["record_versions"] += 1
            counts["medical_records"] += 1

            # Primary vital sign measurement.

            height = 160 + patient_index * 3

            weight = (
                72
                + patient_index * 2
                - visit_index
            )

            systolic = (
                138
                + patient_index
                - visit_index * 6
            )

            diastolic = (
                88
                + patient_index
                - visit_index * 3
            )

            save(
                db,
                VitalSign,
                visit_id=visit.id,
                measured_by_doctor_id=doctor.id,
                measured_at=visit_date + timedelta(
                    minutes=10
                ),
                height_cm=decimal(height),
                weight_kg=decimal(weight),
                temperature_c=decimal("36.7"),
                systolic_bp=systolic,
                diastolic_bp=diastolic,
                pulse_rate=78 - visit_index * 2,
                spo2_percent=decimal("98"),
                respiratory_rate=16,
                blood_glucose_mg_dl=(
                    decimal("96")
                    if patient_index == 2
                    else None
                ),
                pain_score=2,
                notes="Fictional baseline measurement.",
            )

            counts["vital_signs"] += 1

            # One additional measurement per patient.
            # Unmeasured fields intentionally remain null.

            if visit_index == 2:

                save(
                    db,
                    VitalSign,
                    visit_id=visit.id,
                    measured_by_doctor_id=doctor.id,
                    measured_at=visit_date + timedelta(
                        minutes=45
                    ),
                    systolic_bp=systolic - 2,
                    diastolic_bp=diastolic - 1,
                    pulse_rate=74,
                    spo2_percent=decimal("99"),
                    notes="Fictional repeat measurement.",
                )

                counts["vital_signs"] += 1

            # Laboratory report.

            save(
                db,
                LabReport,
                report_code=code("LAB", visit_number),
                visit_id=visit.id,
                ordered_by_doctor_id=doctor.id,
                reviewed_by_doctor_id=doctor.id,
                test_name=scenario["test"],
                test_category=scenario["category"],
                laboratory_name=(
                    f"{hospital.name} Laboratory"
                ),
                specimen_type="Blood",
                clinical_reason=scenario["complaint"],
                priority="routine",
                status="completed",
                ordered_at=visit_date + timedelta(
                    minutes=15
                ),
                sample_collected_at=(
                    visit_date + timedelta(minutes=30)
                ),
                reported_at=visit_date + timedelta(
                    hours=1
                ),
                result_value=scenario["result"],
                result_unit=scenario["unit"],
                reference_range=scenario["reference"],
                result_flag="normal",
                findings="Fictional laboratory result.",
                interpretation=(
                    "Demonstration result only."
                ),
            )

            counts["lab_reports"] += 1

            # Generate twelve prescriptions.

            if visit_number <= 12:

                prescription_number += 1

                prescription = save(
                    db,
                    Prescription,
                    prescription_code=code(
                        "RX",
                        prescription_number,
                    ),
                    visit_id=visit.id,
                    prescribed_by_doctor_id=doctor.id,
                    prescription_date=(
                        visit_date + timedelta(hours=1)
                    ),
                    general_instructions=(
                        "Fictional prescription. "
                        "Not a real treatment instruction."
                    ),
                    status="issued",
                    issued_at=(
                        visit_date + timedelta(hours=1)
                    ),
                )

                counts["prescriptions"] += 1

                item_count = (
                    3
                    if prescription_number <= 6
                    else 2
                )

                for line in range(
                    1,
                    item_count + 1,
                ):

                    save(
                        db,
                        PrescriptionItem,
                        prescription_id=prescription.id,
                        line_number=line,
                        medicine_name=(
                            f"Demo Medicine {line}"
                        ),
                        generic_name=(
                            "Fictional training product"
                        ),
                        strength="Demo strength",
                        dosage_form="Tablet",
                        dose="Demonstration only",
                        frequency="Demo schedule",
                        route="Oral",
                        duration_days=7,
                        quantity=7,
                        quantity_unit="tablets",
                        start_date=visit_date.date(),
                        end_date=(
                            visit_date.date()
                            + timedelta(days=6)
                        ),
                        instructions=(
                            "Synthetic record. "
                            "Do not use as medical advice."
                        ),
                    )

                    counts["prescription_items"] += 1

        visits_by_patient.append(patient_visits)

    # -------------------------------------
    # Patient allergies
    # -------------------------------------

    allergens = [
        "Penicillin",
        "Latex",
        "Peanuts",
        "Dust",
        "Adhesive tape",
    ]

    allergy_types = [
        "medication",
        "environmental",
        "food",
        "environmental",
        "other",
    ]

    for index, patient in enumerate(patients):

        source = visits_by_patient[index][0]

        save(
            db,
            PatientAllergy,
            patient_id=patient.id,
            recorded_by_doctor_id=source.doctor_id,
            source_visit_id=source.id,
            allergen=allergens[index],
            allergy_type=allergy_types[index],
            reaction="Fictional reported reaction",
            severity="mild",
            status="active",
            notes="Synthetic allergy history.",
        )

        counts["patient_allergies"] += 1

    # -------------------------------------
    # Referrals
    # -------------------------------------

    referral_number = 0

    for index, patient in enumerate(patients):

        source = visits_by_patient[index][0]
        target = visits_by_patient[index][1]

        referral_number += 1

        save(
            db,
            Referral,
            referral_code=code(
                "REF",
                referral_number,
            ),
            source_visit_id=source.id,
            referred_by_doctor_id=source.doctor_id,
            target_doctor_id=target.doctor_id,
            target_hospital_id=target.hospital_id,
            target_specialization=(
                SCENARIOS[index]["specialization"]
            ),
            referral_reason=(
                "Specialist or continued clinical review."
            ),
            clinical_summary=(
                SCENARIOS[index]["diagnosis"]
            ),
            priority="routine",
            status="completed",
            referred_at=source.completed_at,
            recommended_by=target.visit_date,
            accepted_at=(
                source.completed_at + timedelta(days=1)
            ),
            completed_at=target.completed_at,
            completed_visit_id=target.id,
            outcome_summary=(
                "Fictional referral completed."
            ),
        )

        counts["referrals"] += 1

    # Additional pending referral for Patient One.

    source = visits_by_patient[0][2]

    save(
        db,
        Referral,
        referral_code=code("REF", 6),
        source_visit_id=source.id,
        referred_by_doctor_id=source.doctor_id,
        target_doctor_id=doctors[1].id,
        target_hospital_id=hospitals[1].id,
        target_specialization="Cardiology",
        referral_reason="Continued specialist review.",
        clinical_summary=(
            "Previous fictional records available."
        ),
        priority="routine",
        status="pending",
        referred_at=source.completed_at,
        recommended_by=now + timedelta(days=14),
    )

    counts["referrals"] += 1

    # -------------------------------------
    # Follow-ups
    # -------------------------------------

    follow_up_number = 0

    for index, patient in enumerate(patients):

        source = visits_by_patient[index][2]

        for follow_index in range(2):

            follow_up_number += 1

            due_at = (
                now - timedelta(days=3)
                if follow_index == 0
                else now + timedelta(days=14 + index)
            )

            save(
                db,
                FollowUp,
                follow_up_code=code(
                    "FUP",
                    follow_up_number,
                ),
                source_visit_id=source.id,
                recommended_by_doctor_id=source.doctor_id,
                target_doctor_id=source.doctor_id,
                target_hospital_id=source.hospital_id,
                follow_up_type=(
                    "treatment_review"
                    if follow_index == 0
                    else "general"
                ),
                reason="Review clinical progress.",
                instructions=(
                    "Bring previous medical records."
                ),
                priority="routine",
                recommended_at=source.completed_at,
                due_at=due_at,
                status=(
                    "pending"
                    if follow_index == 0
                    else "scheduled"
                ),
            )

            counts["follow_ups"] += 1

    # -------------------------------------
    # Appointments
    # -------------------------------------

    appointment_number = 0

    for index, patient in enumerate(patients):

        source = visits_by_patient[index][2]

        # One historical missed appointment.

        appointment_number += 1

        past_start = now - timedelta(days=3)

        save(
            db,
            Appointment,
            appointment_code=code(
                "APT",
                appointment_number,
            ),
            patient_id=patient.id,
            doctor_id=source.doctor_id,
            hospital_id=source.hospital_id,
            scheduled_by_doctor_id=source.doctor_id,
            appointment_type="consultation",
            appointment_reason="Clinical review.",
            scheduled_start_at=past_start,
            scheduled_end_at=(
                past_start + timedelta(minutes=30)
            ),
            status="no_show",
            notes="Fictional missed appointment.",
        )

        counts["appointments"] += 1

        # One upcoming confirmed appointment.

        appointment_number += 1

        future_start = now + timedelta(
            days=14 + index
        )

        follow_up = require_record(
            db,
            FollowUp,
            follow_up_code=code(
                "FUP",
                index * 2 + 2,
            ),
        )

        save(
            db,
            Appointment,
            appointment_code=code(
                "APT",
                appointment_number,
            ),
            patient_id=patient.id,
            doctor_id=source.doctor_id,
            hospital_id=source.hospital_id,
            scheduled_by_doctor_id=source.doctor_id,
            follow_up_id=follow_up.id,
            appointment_type="follow_up",
            appointment_reason=(
                "Scheduled treatment review."
            ),
            scheduled_start_at=future_start,
            scheduled_end_at=(
                future_start + timedelta(minutes=30)
            ),
            status="confirmed",
            confirmed_at=now,
            notes="Fictional upcoming appointment.",
        )

        counts["appointments"] += 1

    return counts


# -----------------------------------------
# Transaction management
# -----------------------------------------

def main():

    with SessionLocal() as db:

        try:

            verify_environment(db)

            patients, doctors, hospitals = (
                load_identities(db)
            )

            existing = db.scalar(
                select(HospitalVisit.id)
                .where(
                    HospitalVisit.visit_code.startswith(
                        SEED_PREFIX
                    )
                )
                .limit(1)
            )

            if existing is not None:

                print(
                    "Clinical seed records already exist."
                )

                print(
                    "No new records inserted. "
                    "Existing records were not modified."
                )

                return

            counts = seed_clinical_data(
                db,
                patients,
                doctors,
                hospitals,
            )

            total = sum(counts.values())

            if total != 153:
                raise RuntimeError(
                    f"Unexpected seed count: {total}"
                )

            db.commit()

            print("=" * 60)
            print("CLINICAL SEED DATA CREATED")
            print("=" * 60)

            for name, count in counts.items():
                print(f"{name}: {count}")

            print("-" * 60)
            print(f"Total new records: {total}")
            print("Transaction committed successfully.")
            print("=" * 60)

        except Exception:

            db.rollback()

            print(
                "Clinical seeding failed. "
                "Transaction rolled back."
            )

            raise


if __name__ == "__main__":
    main()
