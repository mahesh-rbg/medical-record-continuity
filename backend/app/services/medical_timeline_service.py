
from sqlalchemy import (
    cast,
    literal,
    select,
    union_all,
)

from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.models import (
    Appointment,
    Doctor,
    FollowUp,
    Hospital,
    HospitalVisit,
    LabReport,
    MedicalRecord,
    Patient,
    PatientAllergy,
    Prescription,
    Referral,
    VitalSign,
)

from app.schemas.patient_workspace import (
    MedicalTimelineEventResponse,
    MedicalTimelineResponse,
)


TIMELINE_COLLATION = "utf8mb4_unicode_ci"


# ==================================================
# 1. MYSQL TEXT NORMALIZATION
# ==================================================


def normalize_timeline_text(expression):
    return cast(
        expression,
        CHAR(charset="utf8mb4"),
    ).collate(TIMELINE_COLLATION)


def timeline_columns(
    *,
    event_type,
    event_id,
    event_code,
    visit_code,
    title,
    description,
    doctor_name,
    hospital_name,
    status,
    occurred_at,
):
    return (
        normalize_timeline_text(
            literal(event_type)
        ).label("event_type"),

        event_id.label("event_id"),

        normalize_timeline_text(
            event_code
        ).label("event_code"),

        normalize_timeline_text(
            visit_code
        ).label("visit_code"),

        normalize_timeline_text(
            title
        ).label("title"),

        normalize_timeline_text(
            description
        ).label("description"),

        normalize_timeline_text(
            doctor_name
        ).label("doctor_name"),

        normalize_timeline_text(
            hospital_name
        ).label("hospital_name"),

        normalize_timeline_text(
            status
        ).label("status"),

        occurred_at.label("occurred_at"),
    )


def empty_text():
    return literal(None)


# ==================================================
# 2. VISIT-RELATED TIMELINE QUERIES
# ==================================================


def build_visit_event(
    patient_id: int,
    *,
    model,
    event_type,
    event_code,
    title,
    description,
    doctor_id,
    occurred_at,
    status,
    visit_fk=None,
    filters=(),
):
    statement = select(
        *timeline_columns(
            event_type=event_type,
            event_id=model.id,
            event_code=event_code,
            visit_code=HospitalVisit.visit_code,
            title=title,
            description=description,
            doctor_name=Doctor.full_name,
            hospital_name=Hospital.name,
            status=status,
            occurred_at=occurred_at,
        )
    ).select_from(model)

    if model is not HospitalVisit:
        statement = statement.join(
            HospitalVisit,
            visit_fk == HospitalVisit.id,
        )

    return (
        statement
        .join(
            Doctor,
            doctor_id == Doctor.id,
        )
        .join(
            Hospital,
            HospitalVisit.hospital_id == Hospital.id,
        )
        .where(
            HospitalVisit.patient_id == patient_id,
            HospitalVisit.status != "cancelled",
            occurred_at.is_not(None),
            *filters,
        )
    )


# ==================================================
# 3. BUILD COMPLETE TIMELINE QUERY
# ==================================================


def build_timeline_query(patient_id: int):

    # ----------------------------------------------
    # Hospital visits
    # ----------------------------------------------

    visits = build_visit_event(
        patient_id,
        model=HospitalVisit,
        event_type="hospital_visit",
        event_code=HospitalVisit.visit_code,
        title=literal("Hospital visit"),
        description=HospitalVisit.chief_complaint,
        doctor_id=HospitalVisit.doctor_id,
        occurred_at=HospitalVisit.visit_date,
        status=HospitalVisit.status,
    )

    # ----------------------------------------------
    # Finalized and amended medical records
    # ----------------------------------------------

    records = build_visit_event(
        patient_id,
        model=MedicalRecord,
        event_type="medical_record",
        event_code=MedicalRecord.record_code,
        title=literal("Medical record finalized"),
        description=MedicalRecord.final_diagnosis,
        doctor_id=MedicalRecord.finalized_by_doctor_id,
        occurred_at=MedicalRecord.finalized_at,
        status=MedicalRecord.status,
        visit_fk=MedicalRecord.visit_id,
        filters=(
            MedicalRecord.is_archived.is_(False),
            MedicalRecord.status.in_(
                ["finalized", "amended"]
            ),
        ),
    )

    # ----------------------------------------------
    # Issued prescriptions
    # ----------------------------------------------

    prescriptions = build_visit_event(
        patient_id,
        model=Prescription,
        event_type="prescription",
        event_code=Prescription.prescription_code,
        title=literal("Prescription issued"),
        description=Prescription.general_instructions,
        doctor_id=Prescription.prescribed_by_doctor_id,
        occurred_at=Prescription.issued_at,
        status=Prescription.status,
        visit_fk=Prescription.visit_id,
        filters=(
            Prescription.status == "issued",
        ),
    )

    # ----------------------------------------------
    # Completed laboratory reports
    # ----------------------------------------------

    lab_reports = build_visit_event(
        patient_id,
        model=LabReport,
        event_type="lab_report",
        event_code=LabReport.report_code,
        title=LabReport.test_name,
        description=LabReport.findings,
        doctor_id=LabReport.ordered_by_doctor_id,
        occurred_at=LabReport.reported_at,
        status=LabReport.status,
        visit_fk=LabReport.visit_id,
        filters=(
            LabReport.status == "completed",
        ),
    )

    # ----------------------------------------------
    # Specialist referrals
    # ----------------------------------------------

    referrals = build_visit_event(
        patient_id,
        model=Referral,
        event_type="referral",
        event_code=Referral.referral_code,
        title=literal("Specialist referral"),
        description=Referral.referral_reason,
        doctor_id=Referral.referred_by_doctor_id,
        occurred_at=Referral.referred_at,
        status=Referral.status,
        visit_fk=Referral.source_visit_id,
    )

    # ----------------------------------------------
    # Follow-up recommendations
    # ----------------------------------------------

    follow_ups = build_visit_event(
        patient_id,
        model=FollowUp,
        event_type="follow_up",
        event_code=FollowUp.follow_up_code,
        title=literal("Follow-up recommended"),
        description=FollowUp.reason,
        doctor_id=FollowUp.recommended_by_doctor_id,
        occurred_at=FollowUp.recommended_at,
        status=FollowUp.status,
        visit_fk=FollowUp.source_visit_id,
    )

    # ----------------------------------------------
    # Vital signs
    # ----------------------------------------------

    vital_signs = build_visit_event(
        patient_id,
        model=VitalSign,
        event_type="vital_sign",
        event_code=empty_text(),
        title=literal("Vital signs recorded"),
        description=VitalSign.notes,
        doctor_id=VitalSign.measured_by_doctor_id,
        occurred_at=VitalSign.measured_at,
        status=empty_text(),
        visit_fk=VitalSign.visit_id,
    )

    # ----------------------------------------------
    # Appointments
    # ----------------------------------------------

    appointments = (
        select(
            *timeline_columns(
                event_type="appointment",
                event_id=Appointment.id,
                event_code=Appointment.appointment_code,
                visit_code=empty_text(),
                title=literal("Appointment created"),
                description=Appointment.appointment_reason,
                doctor_name=Doctor.full_name,
                hospital_name=Hospital.name,
                status=Appointment.status,
                occurred_at=Appointment.created_at,
            )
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
    )

    # ----------------------------------------------
    # Patient allergies
    # ----------------------------------------------

    allergies = (
        select(
            *timeline_columns(
                event_type="allergy",
                event_id=PatientAllergy.id,
                event_code=empty_text(),
                visit_code=empty_text(),
                title=PatientAllergy.allergen,
                description=PatientAllergy.reaction,
                doctor_name=Doctor.full_name,
                hospital_name=empty_text(),
                status=PatientAllergy.status,
                occurred_at=PatientAllergy.created_at,
            )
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
    )

    # ----------------------------------------------
    # Combine all nine timeline categories
    # ----------------------------------------------

    return union_all(
        visits,
        records,
        prescriptions,
        lab_reports,
        appointments,
        referrals,
        follow_ups,
        vital_signs,
        allergies,
    ).subquery("medical_timeline")


# ==================================================
# 4. RETRIEVE PAGINATED MEDICAL TIMELINE
# ==================================================


def get_patient_medical_timeline(
    db: DBSession,
    patient: Patient,
    *,
    offset: int = 0,
    limit: int = 20,
) -> MedicalTimelineResponse:

    if offset < 0 or not 1 <= limit <= 100:
        raise ValueError(
            "Invalid timeline pagination."
        )

    timeline = build_timeline_query(
        patient.id
    )

    statement = (
        select(timeline)
        .order_by(
            timeline.c.occurred_at.desc(),
            timeline.c.event_type.asc(),
            timeline.c.event_id.desc(),
        )
        .offset(offset)
        .limit(limit + 1)
    )

    rows = db.execute(
        statement
    ).mappings().all()

    has_more = len(rows) > limit

    events = []

    for row in rows[:limit]:

        values = dict(row)

        values.pop("event_id")

        events.append(
            MedicalTimelineEventResponse.model_validate(
                values
            )
        )

    return MedicalTimelineResponse(
        patient_code=patient.patient_code,
        events=events,
        offset=offset,
        limit=limit,
        returned_count=len(events),
        has_more=has_more,
        generated_at=utc_now(),
    )
