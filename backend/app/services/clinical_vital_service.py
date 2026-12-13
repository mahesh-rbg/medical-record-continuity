
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.dependencies.clinical import (
    ClinicalContext,
)

from app.models import (
    Doctor,
    HospitalVisit,
    VitalSign,
)

from app.schemas.clinical_vital import (
    CreateVitalSignRequest,
    ClinicalVitalSignResponse,
)

from app.services.clinical_visit_service import (
    ClinicalVisitNotFound,
    ClinicalVisitConflict,
    get_clinical_visit,
    require_editable_visit,
    ensure_record_not_finalized,
)


def serialize_vital_sign(
    vital: VitalSign,
    visit: HospitalVisit,
    doctor: Doctor,
) -> ClinicalVitalSignResponse:

    return ClinicalVitalSignResponse(
        vital_id=vital.id,
        visit_code=visit.visit_code,

        measured_by_doctor_code=doctor.doctor_code,
        measured_by_doctor_name=doctor.full_name,

        measured_at=vital.measured_at,

        height_cm=vital.height_cm,
        weight_kg=vital.weight_kg,
        temperature_c=vital.temperature_c,

        systolic_bp=vital.systolic_bp,
        diastolic_bp=vital.diastolic_bp,
        pulse_rate=vital.pulse_rate,

        spo2_percent=vital.spo2_percent,
        respiratory_rate=vital.respiratory_rate,

        blood_glucose_mg_dl=(
            vital.blood_glucose_mg_dl
        ),

        pain_score=vital.pain_score,
        bmi=vital.bmi,
        notes=vital.notes,

        created_at=vital.created_at,
    )


# ==========================================
# Record a new measurement
# ==========================================


def create_vital_sign(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    data: CreateVitalSignRequest,
) -> tuple[ClinicalVitalSignResponse, int]:

    visit = require_editable_visit(
        db,
        context=context,
        visit_code=visit_code,
    )

    ensure_record_not_finalized(
        db,
        visit,
    )

    now = utc_now()

    vital = VitalSign(
        visit_id=visit.id,

        measured_by_doctor_id=(
            context.doctor.id
        ),

        measured_at=now,
        created_at=now,

        **data.model_dump(),
    )

    db.add(vital)
    db.flush()
    db.refresh(vital)

    return (
        serialize_vital_sign(
            vital,
            visit,
            context.doctor,
        ),
        vital.id,
    )


# ==========================================
# Measurement history
# ==========================================


def list_vital_signs(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    offset: int = 0,
    limit: int = 20,
) -> tuple[
    list[ClinicalVitalSignResponse],
    None,
]:

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Cancelled consultation is unavailable "
            "for clinical measurements."
        )

    statement = (
        select(VitalSign, Doctor)
        .join(
            Doctor,
            Doctor.id
            == VitalSign.measured_by_doctor_id,
        )
        .where(
            VitalSign.visit_id == visit.id,
        )
        .order_by(
            VitalSign.measured_at.desc(),
            VitalSign.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    rows = db.execute(
        statement
    ).all()

    payload = [
        serialize_vital_sign(
            vital,
            visit,
            doctor,
        )
        for vital, doctor in rows
    ]

    return payload, None


# ==========================================
# Individual measurement
# ==========================================


def get_vital_sign(
    db: DBSession,
    *,
    context: ClinicalContext,
    visit_code: str,
    vital_id: int,
) -> tuple[ClinicalVitalSignResponse, int]:

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=visit_code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Cancelled consultation is unavailable "
            "for clinical measurements."
        )

    statement = (
        select(VitalSign, Doctor)
        .join(
            Doctor,
            Doctor.id
            == VitalSign.measured_by_doctor_id,
        )
        .where(
            VitalSign.id == vital_id,
            VitalSign.visit_id == visit.id,
        )
    )

    row = db.execute(
        statement
    ).one_or_none()

    if row is None:
        raise ClinicalVisitNotFound(
            "Measurement not found."
        )

    vital, doctor = row

    return (
        serialize_vital_sign(
            vital,
            visit,
            doctor,
        ),
        vital.id,
    )
