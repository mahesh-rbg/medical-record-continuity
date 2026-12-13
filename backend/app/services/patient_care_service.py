
from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.database.mixins import utc_now

from app.models import (
    Appointment,
    Referral,
    FollowUp,
    VitalSign,
    AuditLog,
    PatientAllergy,
    HospitalVisit,
    Doctor,
    Hospital,
)

from app.schemas.patient_care import (
    AppointmentResponse,
    ReferralResponse,
    FollowUpResponse,
    VitalSignResponse,
    HealthTrendPoint,
    HealthTrendsResponse,
    PatientAllergyResponse,
    PatientAccessHistoryResponse,
)


# -----------------------------------------
# Explicit response field mapping
# -----------------------------------------

def build_response(schema, instance, **extra):
    values = {}

    for field_name in schema.model_fields:
        if field_name in extra:
            values[field_name] = extra[field_name]
        else:
            values[field_name] = getattr(
                instance,
                field_name,
            )

    return schema.model_validate(values)


# -----------------------------------------
# Appointments
# -----------------------------------------

def get_patient_appointments(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[AppointmentResponse]:

    statement = (
        select(
            Appointment,
            Doctor.full_name,
            Hospital.name,
        )
        .select_from(Appointment)
        .join(
            Doctor,
            Appointment.doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            Appointment.hospital_id == Hospital.id,
        )
        .where(
            Appointment.patient_id == patient_id,
        )
        .order_by(
            Appointment.scheduled_start_at.desc(),
            Appointment.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        build_response(
            AppointmentResponse,
            appointment,
            doctor_name=doctor_name,
            hospital_name=hospital_name,
        )
        for appointment, doctor_name, hospital_name
        in rows
    ]


# -----------------------------------------
# Referrals
# -----------------------------------------

def get_patient_referrals(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[ReferralResponse]:

    referring_doctor = aliased(Doctor)
    target_doctor = aliased(Doctor)

    source_hospital = aliased(Hospital)
    target_hospital = aliased(Hospital)

    statement = (
        select(
            Referral,
            HospitalVisit.visit_code,
            referring_doctor.full_name,
            source_hospital.name,
            target_doctor.full_name,
            target_hospital.name,
        )
        .select_from(Referral)
        .join(
            HospitalVisit,
            Referral.source_visit_id
            == HospitalVisit.id,
        )
        .join(
            referring_doctor,
            Referral.referred_by_doctor_id
            == referring_doctor.id,
        )
        .join(
            source_hospital,
            HospitalVisit.hospital_id
            == source_hospital.id,
        )
        .outerjoin(
            target_doctor,
            Referral.target_doctor_id
            == target_doctor.id,
        )
        .outerjoin(
            target_hospital,
            Referral.target_hospital_id
            == target_hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
        .order_by(
            Referral.referred_at.desc(),
            Referral.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        build_response(
            ReferralResponse,
            referral,
            source_visit_code=visit_code,
            referred_by_doctor_name=referring_name,
            source_hospital_name=source_name,
            target_doctor_name=target_doctor_name,
            target_hospital_name=target_hospital_name,
        )
        for (
            referral,
            visit_code,
            referring_name,
            source_name,
            target_doctor_name,
            target_hospital_name,
        ) in rows
    ]


# -----------------------------------------
# Follow-ups
# -----------------------------------------

def get_patient_follow_ups(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[FollowUpResponse]:

    recommending_doctor = aliased(Doctor)
    target_doctor = aliased(Doctor)

    source_hospital = aliased(Hospital)
    target_hospital = aliased(Hospital)

    now = utc_now()

    statement = (
        select(
            FollowUp,
            HospitalVisit.visit_code,
            recommending_doctor.full_name,
            source_hospital.name,
            target_doctor.full_name,
            target_hospital.name,
        )
        .select_from(FollowUp)
        .join(
            HospitalVisit,
            FollowUp.source_visit_id
            == HospitalVisit.id,
        )
        .join(
            recommending_doctor,
            FollowUp.recommended_by_doctor_id
            == recommending_doctor.id,
        )
        .join(
            source_hospital,
            HospitalVisit.hospital_id
            == source_hospital.id,
        )
        .outerjoin(
            target_doctor,
            FollowUp.target_doctor_id
            == target_doctor.id,
        )
        .outerjoin(
            target_hospital,
            FollowUp.target_hospital_id
            == target_hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
        .order_by(
            FollowUp.due_at.desc(),
            FollowUp.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    results = []

    for (
        follow_up,
        visit_code,
        recommending_name,
        source_name,
        target_doctor_name,
        target_hospital_name,
    ) in rows:

        is_overdue = (
            follow_up.status in (
                "pending",
                "scheduled",
            )
            and follow_up.due_at < now
        )

        results.append(
            build_response(
                FollowUpResponse,
                follow_up,
                source_visit_code=visit_code,
                recommended_by_doctor_name=(
                    recommending_name
                ),
                source_hospital_name=source_name,
                target_doctor_name=target_doctor_name,
                target_hospital_name=target_hospital_name,
                is_overdue=is_overdue,
                display_status=(
                    "overdue"
                    if is_overdue
                    else follow_up.status
                ),
            )
        )

    return results


# -----------------------------------------
# BMI calculation
# -----------------------------------------

def calculate_bmi(
    height_cm,
    weight_kg,
) -> float | None:

    if height_cm is None or weight_kg is None:
        return None

    height = float(height_cm)
    weight = float(weight_kg)

    if height <= 0 or weight <= 0:
        return None

    height_m = height / 100

    return round(
        weight / (height_m ** 2),
        2,
    )


# -----------------------------------------
# Vital signs
# -----------------------------------------

def build_vital_sign_query(patient_id: int):
    return (
        select(
            VitalSign,
            HospitalVisit.visit_code,
            Doctor.full_name,
            Hospital.name,
        )
        .select_from(VitalSign)
        .join(
            HospitalVisit,
            VitalSign.visit_id == HospitalVisit.id,
        )
        .join(
            Doctor,
            VitalSign.measured_by_doctor_id
            == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
    )


def get_patient_vital_signs(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[VitalSignResponse]:

    statement = (
        build_vital_sign_query(patient_id)
        .order_by(
            VitalSign.measured_at.desc(),
            VitalSign.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        build_response(
            VitalSignResponse,
            vital,
            visit_code=visit_code,
            doctor_name=doctor_name,
            hospital_name=hospital_name,
            bmi=calculate_bmi(
                vital.height_cm,
                vital.weight_kg,
            ),
        )
        for (
            vital,
            visit_code,
            doctor_name,
            hospital_name,
        ) in rows
    ]


# -----------------------------------------
# Health trends
# -----------------------------------------

def get_patient_health_trends(
    db: Session,
    patient_id: int,
    *,
    limit: int = 100,
) -> HealthTrendsResponse:

    statement = (
        select(VitalSign)
        .select_from(VitalSign)
        .join(
            HospitalVisit,
            VitalSign.visit_id == HospitalVisit.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
        )
        .order_by(
            VitalSign.measured_at.desc(),
            VitalSign.id.desc(),
        )
        .limit(limit)
    )

    measurements = db.scalars(statement).all()

    points = [
        build_response(
            HealthTrendPoint,
            vital,
            bmi=calculate_bmi(
                vital.height_cm,
                vital.weight_kg,
            ),
        )
        for vital in reversed(measurements)
    ]

    return HealthTrendsResponse(
        measurement_count=len(points),
        points=points,
    )


# -----------------------------------------
# Patient allergies
# -----------------------------------------

def get_patient_allergies(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[PatientAllergyResponse]:

    statement = (
        select(
            PatientAllergy,
            Doctor.full_name,
        )
        .select_from(PatientAllergy)
        .join(
            Doctor,
            PatientAllergy.recorded_by_doctor_id
            == Doctor.id,
        )
        .where(
            PatientAllergy.patient_id == patient_id,
        )
        .order_by(
            PatientAllergy.created_at.desc(),
            PatientAllergy.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        build_response(
            PatientAllergyResponse,
            allergy,
            recorded_by_doctor_name=doctor_name,
            recorded_at=allergy.created_at,
        )
        for allergy, doctor_name in rows
    ]


# -----------------------------------------
# Patient access history
# -----------------------------------------

PATIENT_ACCESS_ACTIONS = (
    "patient_access_granted",
    "patient_access_revoked",
    "medical_record_viewed",
    "medical_record_created",
    "medical_record_updated",
    "medical_record_finalized",
    "medical_record_amended",
    "medical_record_archived",
)


def get_patient_access_history(
    db: Session,
    patient_id: int,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[PatientAccessHistoryResponse]:

    statement = (
        select(
            AuditLog,
            Doctor.full_name,
            Hospital.name,
        )
        .select_from(AuditLog)
        .join(
            Doctor,
            AuditLog.actor_doctor_id == Doctor.id,
        )
        .outerjoin(
            Hospital,
            AuditLog.hospital_id == Hospital.id,
        )
        .where(
            AuditLog.target_patient_id == patient_id,
            AuditLog.actor_type == "doctor",
            AuditLog.action.in_(
                PATIENT_ACCESS_ACTIONS
            ),
            AuditLog.outcome == "success",
        )
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(statement).all()

    results = []

    for log, doctor_name, hospital_name in rows:

        metadata = log.event_metadata or {}

        method = (
            metadata.get("verification_method")
            if isinstance(metadata, dict)
            else None
        )

        if method not in ("dob", "otp"):
            method = None

        results.append(
            PatientAccessHistoryResponse(
                doctor_name=doctor_name,
                hospital_name=hospital_name,
                action=log.action,
                outcome=log.outcome,
                verification_method=method,
                occurred_at=log.created_at,
            )
        )

    return results
