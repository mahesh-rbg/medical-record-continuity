from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.hospital import Hospital
from app.models.doctor_hospital import DoctorHospital


# ==================================================
# TEST DATA HELPERS
# ==================================================


def create_patient(
    db: Session,
    number: int = 1,
    aadhaar: str | None = None,
) -> Patient:
    patient = Patient(
        patient_code=f"TESTPAT{number:06d}",
        dummy_aadhaar=aadhaar or f"{number:012d}",
        full_name=f"Test Patient {number}",
        date_of_birth=date(2000, 1, 15),
        gender="Male",
        blood_group="O+",
        phone_number="0000000000",
        email=f"patient{number}@example.test",
        city="Hyderabad",
        state="Telangana",
        is_active=True,
    )

    db.add(patient)
    db.flush()

    return patient


def create_doctor(
    db: Session,
    number: int = 1,
    registration_number: str | None = None,
) -> Doctor:
    doctor = Doctor(
        doctor_code=f"TESTDOC{number:06d}",
        full_name=f"Test Doctor {number}",
        registration_number=(
            registration_number or f"TESTREG{number:06d}"
        ),
        specialization="General Medicine",
        qualification="MBBS",
        phone_number="0000000000",
        email=f"doctor{number}@example.test",
        is_verified=True,
        is_active=True,
    )

    db.add(doctor)
    db.flush()

    return doctor


def create_hospital(
    db: Session,
    number: int = 1,
    hospital_code: str | None = None,
) -> Hospital:
    hospital = Hospital(
        hospital_code=(
            hospital_code or f"TESTHOS{number:06d}"
        ),
        name=f"Test Hospital {number}",
        hospital_type="General",
        registration_number=f"TESTHREG{number:06d}",
        address="Fictional Test Address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500001",
        phone_number="0000000000",
        email=f"hospital{number}@example.test",
        is_active=True,
    )

    db.add(hospital)
    db.flush()

    return hospital


def create_affiliation(
    db: Session,
    doctor: Doctor,
    hospital: Hospital,
) -> DoctorHospital:
    affiliation = DoctorHospital(
        doctor_id=doctor.id,
        hospital_id=hospital.id,
        department="General Medicine",
        designation="Consultant",
        is_active=True,
    )

    db.add(affiliation)
    db.flush()

    return affiliation


# ==================================================
# PATIENT TESTS
# ==================================================


def test_create_patient(db_session: Session) -> None:
    patient = create_patient(db_session)

    assert patient.id is not None
    assert patient.patient_code == "TESTPAT000001"
    assert patient.dummy_aadhaar == "000000000001"
    assert patient.is_active is True
    assert patient.created_at is not None
    assert patient.updated_at is not None


def test_retrieve_patient(db_session: Session) -> None:
    patient = create_patient(db_session)

    result = db_session.execute(
        select(Patient).where(
            Patient.dummy_aadhaar == patient.dummy_aadhaar
        )
    ).scalar_one()

    assert result.id == patient.id
    assert result.full_name == "Test Patient 1"


def test_update_patient(db_session: Session) -> None:
    patient = create_patient(db_session)

    patient.city = "Secunderabad"

    db_session.flush()
    db_session.refresh(patient)

    assert patient.city == "Secunderabad"


def test_duplicate_patient_aadhaar(
    db_session: Session,
) -> None:
    create_patient(db_session, number=1)

    with pytest.raises(IntegrityError) as error:
        create_patient(
            db_session,
            number=2,
            aadhaar="000000000001",
        )

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


def test_duplicate_patient_code(
    db_session: Session,
) -> None:
    create_patient(db_session, number=1)

    with pytest.raises(IntegrityError) as error:
        create_patient(
            db_session,
            number=1,
            aadhaar="000000000002",
        )

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


def test_deactivate_patient(
    db_session: Session,
) -> None:
    patient = create_patient(db_session)

    patient.is_active = False

    db_session.flush()
    db_session.refresh(patient)

    assert patient.is_active is False


def test_delete_unreferenced_patient(
    db_session: Session,
) -> None:
    patient = create_patient(db_session)
    patient_id = patient.id

    db_session.delete(patient)
    db_session.flush()

    assert db_session.get(Patient, patient_id) is None


# ==================================================
# DOCTOR TESTS
# ==================================================


def test_create_doctor(db_session: Session) -> None:
    doctor = create_doctor(db_session)

    assert doctor.id is not None
    assert doctor.doctor_code == "TESTDOC000001"
    assert doctor.is_verified is True
    assert doctor.is_active is True


def test_retrieve_doctor(db_session: Session) -> None:
    doctor = create_doctor(db_session)

    result = db_session.execute(
        select(Doctor).where(
            Doctor.doctor_code == doctor.doctor_code
        )
    ).scalar_one()

    assert result.id == doctor.id


def test_update_doctor_specialization(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)

    doctor.specialization = "Cardiology"

    db_session.flush()
    db_session.refresh(doctor)

    assert doctor.specialization == "Cardiology"


def test_doctor_verification_status(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)

    doctor.is_verified = False

    db_session.flush()
    db_session.refresh(doctor)

    assert doctor.is_verified is False


def test_duplicate_doctor_registration(
    db_session: Session,
) -> None:
    create_doctor(db_session, number=1)

    with pytest.raises(IntegrityError) as error:
        create_doctor(
            db_session,
            number=2,
            registration_number="TESTREG000001",
        )

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


def test_duplicate_doctor_code(
    db_session: Session,
) -> None:
    create_doctor(db_session, number=1)

    with pytest.raises(IntegrityError) as error:
        create_doctor(
            db_session,
            number=1,
            registration_number="TESTREG000002",
        )

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


# ==================================================
# HOSPITAL TESTS
# ==================================================


def test_create_hospital(db_session: Session) -> None:
    hospital = create_hospital(db_session)

    assert hospital.id is not None
    assert hospital.hospital_code == "TESTHOS000001"
    assert hospital.is_active is True


def test_retrieve_hospital(db_session: Session) -> None:
    hospital = create_hospital(db_session)

    result = db_session.execute(
        select(Hospital).where(
            Hospital.hospital_code == hospital.hospital_code
        )
    ).scalar_one()

    assert result.id == hospital.id


def test_update_hospital(db_session: Session) -> None:
    hospital = create_hospital(db_session)

    hospital.name = "Updated Test Hospital"

    db_session.flush()
    db_session.refresh(hospital)

    assert hospital.name == "Updated Test Hospital"


def test_duplicate_hospital_code(
    db_session: Session,
) -> None:
    create_hospital(db_session, number=1)

    with pytest.raises(IntegrityError) as error:
        create_hospital(
            db_session,
            number=2,
            hospital_code="TESTHOS000001",
        )

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


def test_deactivate_hospital(
    db_session: Session,
) -> None:
    hospital = create_hospital(db_session)

    hospital.is_active = False

    db_session.flush()
    db_session.refresh(hospital)

    assert hospital.is_active is False


# ==================================================
# DOCTOR-HOSPITAL AFFILIATION TESTS
# ==================================================


def test_create_doctor_hospital_affiliation(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    affiliation = create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    assert affiliation.id is not None
    assert affiliation.doctor_id == doctor.id
    assert affiliation.hospital_id == hospital.id
    assert affiliation.is_active is True


def test_doctor_multiple_hospitals(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)

    hospital_one = create_hospital(db_session, number=1)
    hospital_two = create_hospital(db_session, number=2)

    create_affiliation(db_session, doctor, hospital_one)
    create_affiliation(db_session, doctor, hospital_two)

    affiliations = db_session.execute(
        select(DoctorHospital).where(
            DoctorHospital.doctor_id == doctor.id
        )
    ).scalars().all()

    assert len(affiliations) == 2


def test_hospital_multiple_doctors(
    db_session: Session,
) -> None:
    hospital = create_hospital(db_session)

    doctor_one = create_doctor(db_session, number=1)
    doctor_two = create_doctor(db_session, number=2)

    create_affiliation(db_session, doctor_one, hospital)
    create_affiliation(db_session, doctor_two, hospital)

    affiliations = db_session.execute(
        select(DoctorHospital).where(
            DoctorHospital.hospital_id == hospital.id
        )
    ).scalars().all()

    assert len(affiliations) == 2


def test_duplicate_doctor_hospital_affiliation(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    create_affiliation(db_session, doctor, hospital)

    with pytest.raises(IntegrityError) as error:
        create_affiliation(db_session, doctor, hospital)

    assert error.value.orig.args[0] == 1062

    db_session.rollback()


def test_invalid_doctor_foreign_key(
    db_session: Session,
) -> None:
    hospital = create_hospital(db_session)

    affiliation = DoctorHospital(
        doctor_id=-1,
        hospital_id=hospital.id,
        department="General Medicine",
        is_active=True,
    )

    db_session.add(affiliation)

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert error.value.orig.args[0] == 1452

    db_session.rollback()


def test_invalid_hospital_foreign_key(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)

    affiliation = DoctorHospital(
        doctor_id=doctor.id,
        hospital_id=-1,
        department="General Medicine",
        is_active=True,
    )

    db_session.add(affiliation)

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert error.value.orig.args[0] == 1452

    db_session.rollback()


def test_deactivate_doctor_hospital_affiliation(
    db_session: Session,
) -> None:
    doctor = create_doctor(db_session)
    hospital = create_hospital(db_session)

    affiliation = create_affiliation(
        db_session,
        doctor,
        hospital,
    )

    affiliation.is_active = False

    db_session.flush()
    db_session.refresh(affiliation)

    assert affiliation.is_active is False