
from datetime import (
    datetime,
    timedelta,
    timezone,
)

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Doctor,
    Hospital,
    DoctorHospital,
    HospitalVisit,
    Appointment,
    Referral,
    FollowUp,
    Patient,
)

from app.models import Session as AuthSession

from app.schemas.doctor import (
    DoctorProfileResponse,
    DoctorHospitalResponse,
    DoctorDashboardCounts,
    DoctorDashboardResponse,
    DoctorAccessSummaryResponse,
)

from app.services.patient_access_service import (
    list_active_access_grants,
)


# India Standard Time.
# Used for local hospital calendar-day statistics.
IST = timezone(timedelta(hours=5, minutes=30))


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


def get_local_day_bounds():
    local_now = datetime.now(IST)

    local_start = local_now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    local_end = local_start + timedelta(days=1)

    start_utc = local_start.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    end_utc = local_end.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    return start_utc, end_utc


def count_rows(db: Session, statement) -> int:
    return int(db.scalar(statement) or 0)


# ============================================================
# DOCTOR PROFILE
# ============================================================

def get_doctor_profile(
    doctor: Doctor,
) -> DoctorProfileResponse:
    return DoctorProfileResponse.model_validate(
        doctor
    )


# ============================================================
# HOSPITAL INFORMATION
# ============================================================

def serialize_hospital(
    hospital: Hospital,
    affiliation: DoctorHospital,
) -> DoctorHospitalResponse:
    return DoctorHospitalResponse(
        hospital_id=hospital.id,
        hospital_code=hospital.hospital_code,
        hospital_name=hospital.name,
        hospital_type=hospital.hospital_type,
        department=affiliation.department,
        designation=affiliation.designation,
        address=hospital.address,
        city=hospital.city,
        state=hospital.state,
        postal_code=hospital.postal_code,
        phone_number=hospital.phone_number,
        email=hospital.email,
    )


def get_doctor_hospitals(
    db: Session,
    doctor_id: int,
) -> list[DoctorHospitalResponse]:

    statement = (
        select(Hospital, DoctorHospital)
        .join(
            DoctorHospital,
            DoctorHospital.hospital_id == Hospital.id,
        )
        .where(
            DoctorHospital.doctor_id == doctor_id,
            DoctorHospital.is_active.is_(True),
            Hospital.is_active.is_(True),
        )
        .order_by(Hospital.name.asc())
    )

    rows = db.execute(statement).all()

    return [
        serialize_hospital(hospital, affiliation)
        for hospital, affiliation in rows
    ]


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

def get_doctor_dashboard_counts(
    db: Session,
    *,
    doctor_id: int,
    hospital_id: int,
    session: AuthSession,
) -> DoctorDashboardCounts:

    now = utc_now()

    day_start, day_end = get_local_day_bounds()

    visit_scope = (
        HospitalVisit.doctor_id == doctor_id,
        HospitalVisit.hospital_id == hospital_id,
        HospitalVisit.status != "cancelled",
    )

    todays_visits = count_rows(
        db,
        select(func.count(HospitalVisit.id)).where(
            *visit_scope,
            HospitalVisit.visit_date >= day_start,
            HospitalVisit.visit_date < day_end,
        ),
    )

    total_visits = count_rows(
        db,
        select(func.count(HospitalVisit.id)).where(
            *visit_scope,
        ),
    )

    in_progress_visits = count_rows(
        db,
        select(func.count(HospitalVisit.id)).where(
            *visit_scope,
            HospitalVisit.status == "in_progress",
        ),
    )

    completed_visits = count_rows(
        db,
        select(func.count(HospitalVisit.id)).where(
            *visit_scope,
            HospitalVisit.status == "completed",
        ),
    )

    upcoming_appointments = count_rows(
        db,
        select(func.count(Appointment.id)).where(
            Appointment.doctor_id == doctor_id,
            Appointment.hospital_id == hospital_id,
            Appointment.status.in_(
                ["scheduled", "confirmed"]
            ),
            Appointment.scheduled_start_at >= now,
        ),
    )

    active_referrals = count_rows(
        db,
        select(func.count(Referral.id))
        .join(
            HospitalVisit,
            Referral.source_visit_id == HospitalVisit.id,
        )
        .where(
            Referral.referred_by_doctor_id == doctor_id,
            HospitalVisit.hospital_id == hospital_id,
            HospitalVisit.status != "cancelled",
            Referral.status.in_(
                ["pending", "accepted", "scheduled"]
            ),
        ),
    )

    follow_up_scope = (
        FollowUp.recommended_by_doctor_id == doctor_id,
        HospitalVisit.hospital_id == hospital_id,
        HospitalVisit.status != "cancelled",
        FollowUp.status.in_(
            ["pending", "scheduled"]
        ),
    )

    pending_follow_ups = count_rows(
        db,
        select(func.count(FollowUp.id))
        .join(
            HospitalVisit,
            FollowUp.source_visit_id == HospitalVisit.id,
        )
        .where(*follow_up_scope),
    )

    overdue_follow_ups = count_rows(
        db,
        select(func.count(FollowUp.id))
        .join(
            HospitalVisit,
            FollowUp.source_visit_id == HospitalVisit.id,
        )
        .where(
            *follow_up_scope,
            FollowUp.due_at < now,
        ),
    )

    active_grants = list_active_access_grants(
        db,
        session,
    )

    active_grant_count = sum(
        1
        for grant in active_grants
        if grant.hospital_id == hospital_id
        and grant.doctor_id == doctor_id
    )

    return DoctorDashboardCounts(
        todays_visits=todays_visits,
        total_visits=total_visits,
        in_progress_visits=in_progress_visits,
        completed_visits=completed_visits,
        upcoming_appointments=upcoming_appointments,
        active_referrals=active_referrals,
        pending_follow_ups=pending_follow_ups,
        overdue_follow_ups=overdue_follow_ups,
        active_patient_access_grants=active_grant_count,
    )


def get_doctor_dashboard(
    db: Session,
    *,
    doctor: Doctor,
    hospital: Hospital,
    affiliation: DoctorHospital,
    session: AuthSession,
) -> DoctorDashboardResponse:

    counts = get_doctor_dashboard_counts(
        db,
        doctor_id=doctor.id,
        hospital_id=hospital.id,
        session=session,
    )

    return DoctorDashboardResponse(
        doctor_code=doctor.doctor_code,
        doctor_name=doctor.full_name,
        specialization=doctor.specialization,
        hospital=serialize_hospital(
            hospital,
            affiliation,
        ),
        counts=counts,
        generated_at=utc_now(),
    )


# ============================================================
# ACTIVE PATIENT ACCESS
# ============================================================

def get_doctor_active_patients(
    db: Session,
    *,
    session: AuthSession,
    hospital_id: int,
) -> list[DoctorAccessSummaryResponse]:

    now = utc_now()

    grants = list_active_access_grants(
        db,
        session,
    )

    results = []

    for grant in grants:

        if grant.hospital_id != hospital_id:
            continue

        if grant.doctor_id != session.doctor_id:
            continue

        patient = db.get(
            Patient,
            grant.patient_id,
        )

        if patient is None or not patient.is_active:
            continue

        remaining_seconds = int(
            (grant.expires_at - now).total_seconds()
        )

        if remaining_seconds <= 0:
            continue

        results.append(
            DoctorAccessSummaryResponse(
                grant_id=grant.id,
                patient_code=patient.patient_code,
                patient_name=patient.full_name,
                hospital_id=grant.hospital_id,
                verification_method=grant.verification_method,
                access_reason=grant.access_reason,
                granted_at=grant.created_at,
                expires_at=grant.expires_at,
                remaining_seconds=remaining_seconds,
            )
        )

    results.sort(
        key=lambda item: item.granted_at,
        reverse=True,
    )

    return results
