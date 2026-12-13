
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.mixins import utc_now

from app.models import (
    Patient,
    Doctor,
    Hospital,
    HospitalVisit,
    MedicalRecord,
    Prescription,
    LabReport,
    Appointment,
    Referral,
    FollowUp,
)

from app.schemas.patient import (
    PatientProfileResponse,
    PatientDashboardCounts,
    RecentVisitResponse,
    PatientDashboardResponse,
)


# -----------------------------------------
# Patient profile utilities
# -----------------------------------------

def calculate_age(date_of_birth: date) -> int:
    today = date.today()

    return (
        today.year
        - date_of_birth.year
        - (
            (today.month, today.day)
            < (date_of_birth.month, date_of_birth.day)
        )
    )


def mask_aadhaar(dummy_aadhaar: str) -> str:
    return f"XXXX-XXXX-{dummy_aadhaar[-4:]}"


def get_patient_profile(
    patient: Patient,
) -> PatientProfileResponse:

    return PatientProfileResponse(
        patient_code=patient.patient_code,
        full_name=patient.full_name,
        date_of_birth=patient.date_of_birth,
        age=calculate_age(patient.date_of_birth),
        gender=patient.gender,
        blood_group=patient.blood_group,
        phone_number=patient.phone_number,
        email=patient.email,
        address=patient.address,
        city=patient.city,
        state=patient.state,
        postal_code=patient.postal_code,
        emergency_contact_name=(
            patient.emergency_contact_name
        ),
        emergency_contact_phone=(
            patient.emergency_contact_phone
        ),
        masked_aadhaar=mask_aadhaar(
            patient.dummy_aadhaar
        ),
        created_at=patient.created_at,
        updated_at=patient.updated_at,
    )


# -----------------------------------------
# Database count utility
# -----------------------------------------

def count_rows(
    db: Session,
    statement,
) -> int:

    return int(db.scalar(statement) or 0)


# -----------------------------------------
# Patient dashboard statistics
# -----------------------------------------

def get_patient_dashboard_counts(
    db: Session,
    patient_id: int,
) -> PatientDashboardCounts:

    now = utc_now()

    # Hospital visits

    hospital_visits = count_rows(
        db,
        select(func.count(HospitalVisit.id))
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        ),
    )

    # Finalized and amended medical records

    medical_records = count_rows(
        db,
        select(func.count(MedicalRecord.id))
        .join(
            HospitalVisit,
            MedicalRecord.visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            MedicalRecord.is_archived.is_(False),
            MedicalRecord.status.in_(
                ["finalized", "amended"]
            ),
        ),
    )

    # Issued prescriptions

    prescriptions = count_rows(
        db,
        select(func.count(Prescription.id))
        .join(
            HospitalVisit,
            Prescription.visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            Prescription.status == "issued",
        ),
    )

    # Completed laboratory reports

    lab_reports = count_rows(
        db,
        select(func.count(LabReport.id))
        .join(
            HospitalVisit,
            LabReport.visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            LabReport.status == "completed",
        ),
    )

    # Upcoming appointments

    upcoming_appointments = count_rows(
        db,
        select(func.count(Appointment.id))
        .where(
            Appointment.patient_id == patient_id,
            Appointment.status.in_(
                ["scheduled", "confirmed"]
            ),
            Appointment.scheduled_start_at >= now,
        ),
    )

    # Active referrals

    active_referrals = count_rows(
        db,
        select(func.count(Referral.id))
        .join(
            HospitalVisit,
            Referral.source_visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            Referral.status.in_(
                ["pending", "accepted", "scheduled"]
            ),
        ),
    )

    # Pending follow-ups

    pending_follow_ups = count_rows(
        db,
        select(func.count(FollowUp.id))
        .join(
            HospitalVisit,
            FollowUp.source_visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            FollowUp.status.in_(
                ["pending", "scheduled"]
            ),
        ),
    )

    # Overdue follow-ups

    overdue_follow_ups = count_rows(
        db,
        select(func.count(FollowUp.id))
        .join(
            HospitalVisit,
            FollowUp.source_visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            FollowUp.status.in_(
                ["pending", "scheduled"]
            ),
            FollowUp.due_at < now,
        ),
    )

    return PatientDashboardCounts(
        hospital_visits=hospital_visits,
        medical_records=medical_records,
        prescriptions=prescriptions,
        lab_reports=lab_reports,
        upcoming_appointments=upcoming_appointments,
        active_referrals=active_referrals,
        pending_follow_ups=pending_follow_ups,
        overdue_follow_ups=overdue_follow_ups,
    )


# -----------------------------------------
# Recent hospital visits
# -----------------------------------------

def get_recent_patient_visits(
    db: Session,
    patient_id: int,
    *,
    limit: int = 5,
) -> list[RecentVisitResponse]:

    statement = (
        select(
            HospitalVisit,
            Doctor.full_name.label("doctor_name"),
            Hospital.name.label("hospital_name"),
        )
        .join(
            Doctor,
            HospitalVisit.doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
        .order_by(
            HospitalVisit.visit_date.desc(),
            HospitalVisit.id.desc(),
        )
        .limit(max(1, min(limit, 20)))
    )

    rows = db.execute(statement).all()

    return [
        RecentVisitResponse(
            visit_code=visit.visit_code,
            visit_date=visit.visit_date,
            visit_type=visit.visit_type,
            chief_complaint=visit.chief_complaint,
            status=visit.status,
            doctor_name=doctor_name,
            hospital_name=hospital_name,
        )
        for visit, doctor_name, hospital_name in rows
    ]


# -----------------------------------------
# Complete dashboard response
# -----------------------------------------

def get_patient_dashboard(
    db: Session,
    patient: Patient,
) -> PatientDashboardResponse:

    counts = get_patient_dashboard_counts(
        db,
        patient.id,
    )

    recent_visits = get_recent_patient_visits(
        db,
        patient.id,
    )

    has_data = any(
        value > 0
        for value in counts.model_dump().values()
    )

    return PatientDashboardResponse(
        patient_code=patient.patient_code,
        full_name=patient.full_name,
        counts=counts,
        recent_visits=recent_visits,
        data_status=(
            "available" if has_data else "empty"
        ),
        generated_at=utc_now(),
    )
