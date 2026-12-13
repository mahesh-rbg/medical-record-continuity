
from datetime import date

from sqlalchemy import select, text

from app.core.config import settings

from app.database.session import SessionLocal

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.doctor_hospital import DoctorHospital


# ==========================================
# Fictional patient data
# ==========================================

PATIENTS = [
    {
        "patient_code": "PAT000001",
        "dummy_aadhaar": "000000000001",
        "full_name": "Demo Patient One",
        "date_of_birth": date(2000, 1, 15),
        "gender": "Male",
        "blood_group": "O+",
        "city": "Hyderabad",
        "state": "Telangana",
    },
    {
        "patient_code": "PAT000002",
        "dummy_aadhaar": "000000000002",
        "full_name": "Demo Patient Two",
        "date_of_birth": date(1995, 6, 20),
        "gender": "Female",
        "blood_group": "A+",
        "city": "Hyderabad",
        "state": "Telangana",
    },
    {
        "patient_code": "PAT000003",
        "dummy_aadhaar": "000000000003",
        "full_name": "Demo Patient Three",
        "date_of_birth": date(1985, 9, 10),
        "gender": "Male",
        "blood_group": "B+",
        "city": "Hyderabad",
        "state": "Telangana",
    },
    {
        "patient_code": "PAT000004",
        "dummy_aadhaar": "000000000004",
        "full_name": "Demo Patient Four",
        "date_of_birth": date(1978, 12, 5),
        "gender": "Female",
        "blood_group": "AB+",
        "city": "Bengaluru",
        "state": "Karnataka",
    },
    {
        "patient_code": "PAT000005",
        "dummy_aadhaar": "000000000005",
        "full_name": "Demo Patient Five",
        "date_of_birth": date(2002, 3, 25),
        "gender": "Male",
        "blood_group": "O-",
        "city": "Bengaluru",
        "state": "Karnataka",
    },
]


# ==========================================
# Fictional doctor data
# ==========================================

DOCTORS = [
    {
        "doctor_code": "DOC000001",
        "full_name": "Dr. Demo One",
        "registration_number": "DEMOREG000001",
        "specialization": "General Medicine",
        "qualification": "MBBS, MD",
    },
    {
        "doctor_code": "DOC000002",
        "full_name": "Dr. Demo Two",
        "registration_number": "DEMOREG000002",
        "specialization": "Cardiology",
        "qualification": "MBBS, MD, DM",
    },
    {
        "doctor_code": "DOC000003",
        "full_name": "Dr. Demo Three",
        "registration_number": "DEMOREG000003",
        "specialization": "Orthopedics",
        "qualification": "MBBS, MS",
    },
    {
        "doctor_code": "DOC000004",
        "full_name": "Dr. Demo Four",
        "registration_number": "DEMOREG000004",
        "specialization": "Neurology",
        "qualification": "MBBS, MD, DM",
    },
    {
        "doctor_code": "DOC000005",
        "full_name": "Dr. Demo Five",
        "registration_number": "DEMOREG000005",
        "specialization": "General Medicine",
        "qualification": "MBBS, MD",
    },
]


# ==========================================
# Fictional hospital data
# ==========================================

HOSPITALS = [
    {
        "hospital_code": "HOS000001",
        "name": "Demo General Hospital",
        "hospital_type": "General",
        "registration_number": "DEMOHREG000001",
        "address": "Fictional Hospital Address One",
        "city": "Hyderabad",
        "state": "Telangana",
    },
    {
        "hospital_code": "HOS000002",
        "name": "Demo Specialty Hospital",
        "hospital_type": "Specialty",
        "registration_number": "DEMOHREG000002",
        "address": "Fictional Hospital Address Two",
        "city": "Hyderabad",
        "state": "Telangana",
    },
    {
        "hospital_code": "HOS000003",
        "name": "Demo Medical Centre",
        "hospital_type": "General",
        "registration_number": "DEMOHREG000003",
        "address": "Fictional Hospital Address Three",
        "city": "Bengaluru",
        "state": "Karnataka",
    },
]


# ==========================================
# Doctor-hospital affiliations
# ==========================================

AFFILIATIONS = [
    ("DOC000001", "HOS000001"),
    ("DOC000001", "HOS000003"),
    ("DOC000002", "HOS000002"),
    ("DOC000003", "HOS000001"),
    ("DOC000004", "HOS000002"),
    ("DOC000005", "HOS000003"),
]


# ==========================================
# Environment safety guard
# ==========================================

def verify_seed_environment():

    if settings.APP_ENV != "development":

        raise RuntimeError(
            "Seed data requires development environment."
        )

    if settings.DB_NAME != "medical_record_continuity":

        raise RuntimeError(
            "Unsafe seed database."
        )

    if settings.DB_USER != "medical_app":

        raise RuntimeError(
            "Unexpected database user."
        )

    if settings.DB_HOST not in (
        "localhost",
        "127.0.0.1",
    ):

        raise RuntimeError(
            "Only local databases are allowed."
        )

    if not settings.OTP_SIMULATION_ENABLED:

        raise RuntimeError(
            "Demo OTP simulation must be enabled."
        )


# ==========================================
# Insert or validate existing demo record
# ==========================================

def get_or_create(
    db,
    model,
    code_field,
    values,
):

    code = values[code_field]

    existing = db.scalar(
        select(model).where(
            getattr(model, code_field) == code
        )
    )

    if existing is not None:

        for field, expected in values.items():

            if getattr(existing, field) != expected:

                raise RuntimeError(
                    f"Existing demo record differs: "
                    f"{code}. No overwrite performed."
                )

        return existing, False

    record = model(**values)

    db.add(record)
    db.flush()

    return record, True


# ==========================================
# Seed database
# ==========================================

def seed_demo_data():

    verify_seed_environment()

    created = {
        "patients": 0,
        "doctors": 0,
        "hospitals": 0,
        "affiliations": 0,
    }

    with SessionLocal() as db:

        try:

            database_name = db.execute(
                text("SELECT DATABASE()")
            ).scalar_one()

            if database_name != (
                "medical_record_continuity"
            ):

                raise RuntimeError(
                    "Connected database is unsafe."
                )

            doctors = {}
            hospitals = {}

            # Create fictional patients.

            for number, data in enumerate(
                PATIENTS,
                start=1,
            ):

                values = {
                    **data,
                    "phone_number": "0000000000",
                    "email": (
                        f"demo.patient{number}"
                        "@example.test"
                    ),
                    "address": "Fictional Demo Address",
                    "is_active": True,
                }

                _, inserted = get_or_create(
                    db,
                    Patient,
                    "patient_code",
                    values,
                )

                created["patients"] += int(inserted)

            # Create fictional doctors.

            for number, data in enumerate(
                DOCTORS,
                start=1,
            ):

                values = {
                    **data,
                    "phone_number": "0000000000",
                    "email": (
                        f"demo.doctor{number}"
                        "@example.test"
                    ),
                    "is_verified": True,
                    "is_active": True,
                }

                doctor, inserted = get_or_create(
                    db,
                    Doctor,
                    "doctor_code",
                    values,
                )

                doctors[doctor.doctor_code] = doctor

                created["doctors"] += int(inserted)

            # Create fictional hospitals.

            for number, data in enumerate(
                HOSPITALS,
                start=1,
            ):

                values = {
                    **data,
                    "phone_number": "0000000000",
                    "email": (
                        f"demo.hospital{number}"
                        "@example.test"
                    ),
                    "is_active": True,
                }

                hospital, inserted = get_or_create(
                    db,
                    Hospital,
                    "hospital_code",
                    values,
                )

                hospitals[hospital.hospital_code] = (
                    hospital
                )

                created["hospitals"] += int(inserted)

            # Create doctor-hospital affiliations.

            for doctor_code, hospital_code in AFFILIATIONS:

                doctor = doctors[doctor_code]
                hospital = hospitals[hospital_code]

                existing = db.scalar(
                    select(DoctorHospital).where(
                        DoctorHospital.doctor_id
                        == doctor.id,
                        DoctorHospital.hospital_id
                        == hospital.id,
                    )
                )

                if existing is not None:

                    if (
                        not existing.is_active
                        or existing.department
                        != doctor.specialization
                        or existing.designation
                        != "Consultant"
                    ):

                        raise RuntimeError(
                            "Existing demo affiliation "
                            "differs. No overwrite performed."
                        )

                    continue

                affiliation = DoctorHospital(
                    doctor_id=doctor.id,
                    hospital_id=hospital.id,
                    department=doctor.specialization,
                    designation="Consultant",
                    is_active=True,
                )

                db.add(affiliation)
                db.flush()

                created["affiliations"] += 1

            db.commit()

        except Exception:

            db.rollback()
            raise

    print()
    print("=" * 50)
    print("DEMO SEED DATA COMPLETED")
    print("=" * 50)
    print("Database: medical_record_continuity")
    print("Environment: development")
    print()

    for category, count in created.items():

        print(f"New {category}: {count}")

    print()
    print("Total new records:", sum(created.values()))
    print("Fictional demonstration accounts only.")
    print("=" * 50)


if __name__ == "__main__":

    seed_demo_data()

