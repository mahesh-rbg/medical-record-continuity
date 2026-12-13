
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime
from sqlalchemy import select, or_, and_

from app.database.mixins import utc_now
from app.dependencies.auth import DatabaseSession
from app.dependencies.clinical import AuthorizedClinicalAccess
from app.dependencies.csrf import CSRFProtectedSession

from app.models import (
    Doctor,
    DoctorHospital,
    Hospital,
    HospitalVisit,
    Referral,
    FollowUp,
    Appointment,
)

from app.schemas.patient_care import (
    ReferralResponse,
    FollowUpResponse,
)

from app.services.patient_care_service import build_response

from app.services.audit_service import AuditAction

from app.services.clinical_transaction_service import (
    execute_clinical_transaction,
)

from app.services.clinical_visit_service import (
    get_clinical_visit,
    ClinicalVisitConflict,
    ClinicalVisitNotFound,
)


router = APIRouter(
    prefix="/api/doctor/clinical/{grant_id}",
    tags=["Clinical Care Coordination"],
)


Text = Annotated[str, Field(min_length=3, max_length=2000)]
PositiveID = Annotated[int, Field(strict=True, gt=0)]


class CareRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class CreateReferral(CareRequest):
    source_visit_code: str = Field(min_length=1, max_length=30)
    target_doctor_id: PositiveID
    target_hospital_id: PositiveID
    referral_reason: Text
    clinical_summary: str | None = Field(
        default=None, max_length=5000
    )
    priority: Literal[
        "routine", "urgent", "emergency"
    ] = "routine"
    recommended_by: AwareDatetime | None = None


class CreateFollowUp(CareRequest):
    source_visit_code: str = Field(min_length=1, max_length=30)
    target_doctor_id: PositiveID
    target_hospital_id: PositiveID
    follow_up_type: Literal[
        "treatment_review",
        "lab_result_review",
        "medication_review",
        "post_procedure",
        "chronic_care",
        "general",
    ] = "general"
    reason: Text
    instructions: str | None = Field(
        default=None, max_length=5000
    )
    priority: Literal["routine", "urgent"] = "routine"
    due_at: AwareDatetime


class ReferralTransition(CareRequest):
    action: Literal[
        "accept", "decline", "cancel", "complete"
    ]
    reason: Text | None = None
    completed_visit_code: str | None = Field(
        default=None, max_length=30
    )


class FollowUpTransition(CareRequest):
    action: Literal["cancel", "complete"]
    reason: Text
    completed_visit_code: str | None = Field(
        default=None, max_length=30
    )


def naive_utc(value: datetime | None):
    if value is None:
        return None

    return value.astimezone(
        timezone.utc
    ).replace(tzinfo=None)


def new_code(prefix):
    return prefix + uuid4().hex[:24].upper()


def transaction(
    db, request, response, context,
    action, resource_type, operation,
):
    return execute_clinical_transaction(
        db=db,
        request=request,
        response=response,
        context=context,
        action=action,
        resource_type=resource_type,
        operation=operation,
    )


def source_visit(db, context, code):
    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=code,
        lock=True,
    )

    if visit.status == "cancelled":
        raise ClinicalVisitConflict(
            "Cancelled consultations cannot initiate care."
        )

    return visit


def validate_target(db, doctor_id, hospital_id):
    row = db.execute(
        select(Doctor, Hospital)
        .select_from(DoctorHospital)
        .join(
            Doctor,
            Doctor.id == DoctorHospital.doctor_id,
        )
        .join(
            Hospital,
            Hospital.id == DoctorHospital.hospital_id,
        )
        .where(
            DoctorHospital.doctor_id == doctor_id,
            DoctorHospital.hospital_id == hospital_id,
            DoctorHospital.is_active.is_(True),
            Doctor.is_active.is_(True),
            Doctor.is_verified.is_(True),
            Hospital.is_active.is_(True),
        )
        .with_for_update()
    ).first()

    if row is None:
        raise ClinicalVisitConflict(
            "Target doctor or hospital is unavailable."
        )

    return row[0], row[1]


class CareTargetResponse(BaseModel):
    doctor_id: int
    doctor_code: str
    doctor_name: str
    specialization: str
    hospital_id: int
    hospital_name: str


class ClinicalReferralResponse(ReferralResponse):
    allowed_actions: list[str]


class ClinicalFollowUpResponse(FollowUpResponse):
    allowed_actions: list[str]


def referral_actions(db, item, context):
    if has_active_appointment(db, Referral, item):
        return []

    actions = []

    if is_target(item, context):
        if item.status == "pending":
            actions.extend(["accept", "decline"])

        if item.status in ("accepted", "scheduled"):
            actions.append("complete")

    if is_source(item, context):
        if item.status in (
            "pending", "accepted", "scheduled"
        ):
            actions.append("cancel")

    return actions


def follow_up_actions(db, item, context):
    if has_active_appointment(db, FollowUp, item):
        return []

    actions = []

    if item.status in ("pending", "scheduled"):
        if is_source(item, context):
            actions.append("cancel")

        if is_target(item, context):
            actions.append("complete")

    return actions


def referral_response(db, item, context):
    return build_response(
        ClinicalReferralResponse,
        item,
        allowed_actions=referral_actions(db, item, context),
        source_visit_code=item.source_visit.visit_code,
        referred_by_doctor_name=(
            item.referred_by_doctor.full_name
        ),
        source_hospital_name=item.source_visit.hospital.name,
        target_doctor_name=(
            item.target_doctor.full_name
            if item.target_doctor else None
        ),
        target_hospital_name=(
            item.target_hospital.name
            if item.target_hospital else None
        ),
    )


def follow_up_response(db, item, context):
    return build_response(
        ClinicalFollowUpResponse,
        item,
        allowed_actions=follow_up_actions(db, item, context),
        source_visit_code=item.source_visit.visit_code,
        recommended_by_doctor_name=(
            item.recommended_by_doctor.full_name
        ),
        source_hospital_name=item.source_visit.hospital.name,
        target_doctor_name=(
            item.target_doctor.full_name
            if item.target_doctor else None
        ),
        target_hospital_name=(
            item.target_hospital.name
            if item.target_hospital else None
        ),
    )


def care_scope(model, context):
    return (
        HospitalVisit.patient_id == context.patient.id,
        HospitalVisit.status != "cancelled",
        or_(
            and_(
                HospitalVisit.doctor_id == context.doctor.id,
                HospitalVisit.hospital_id == context.hospital.id,
            ),
            and_(
                model.target_doctor_id == context.doctor.id,
                model.target_hospital_id == context.hospital.id,
            ),
        ),
    )


def get_care_item(db, context, model, code_field, code):
    item = db.scalar(
        select(model)
        .join(
            HospitalVisit,
            model.source_visit_id == HospitalVisit.id,
        )
        .where(
            *care_scope(model, context),
            code_field == code,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if item is None:
        raise ClinicalVisitNotFound(
            "Care coordination resource not found."
        )

    return item


def is_source(item, context):
    return (
        item.source_visit.doctor_id == context.doctor.id
        and item.source_visit.hospital_id == context.hospital.id
    )


def is_target(item, context):
    return (
        item.target_doctor_id == context.doctor.id
        and item.target_hospital_id == context.hospital.id
    )


def completion_visit(db, context, item, code):
    if not code:
        raise ClinicalVisitConflict(
            "A completed consultation code is required."
        )

    visit = get_clinical_visit(
        db,
        context=context,
        visit_code=code,
        lock=True,
    )

    if (
        visit.status != "completed"
        or visit.id == item.source_visit_id
        or visit.visit_date < item.source_visit.visit_date
        or visit.visit_date < (
            item.referred_at
            if isinstance(item, Referral)
            else item.recommended_at
        )
    ):
        raise ClinicalVisitConflict(
            "Select a subsequent completed consultation."
        )

    return visit


def has_active_appointment(
    db, model, item, *, lock=False
):
    if model is Referral:
        field = Appointment.referral_id
    elif model is FollowUp:
        field = Appointment.follow_up_id
    else:
        raise ValueError("Unsupported care coordination model.")

    statement = (
        select(Appointment.id)
        .where(
            field == item.id,
            Appointment.status.in_(
                ["scheduled", "confirmed", "checked_in"]
            ),
        )
        .limit(1)
    )

    if lock:
        statement = statement.with_for_update()

    return db.scalar(statement) is not None


def ensure_no_active_appointment(db, model, item):
    if has_active_appointment(
        db, model, item, lock=True
    ):
        raise ClinicalVisitConflict(
            "Resolve the linked active appointment first."
        )



@router.get(
    "/care-targets",
    response_model=list[CareTargetResponse],
)
def care_targets(
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
):
    def operation():
        rows = db.execute(
            select(Doctor, Hospital)
            .select_from(DoctorHospital)
            .join(
                Doctor,
                Doctor.id == DoctorHospital.doctor_id,
            )
            .join(
                Hospital,
                Hospital.id == DoctorHospital.hospital_id,
            )
            .where(
                DoctorHospital.is_active.is_(True),
                Doctor.is_active.is_(True),
                Doctor.is_verified.is_(True),
                Hospital.is_active.is_(True),
            )
            .order_by(Doctor.id, Hospital.id)
            .offset(offset)
            .limit(limit)
        ).all()

        return [
            {
                "doctor_id": doctor.id,
                "doctor_code": doctor.doctor_code,
                "doctor_name": doctor.full_name,
                "specialization": doctor.specialization,
                "hospital_id": hospital.id,
                "hospital_name": hospital.name,
            }
            for doctor, hospital in rows
        ], None

    return transaction(
        db, request, response, context,
        AuditAction.CARE_TARGETS_VIEWED,
        "doctor", operation,
    )


@router.post(
    "/referrals",
    response_model=ClinicalReferralResponse,
    status_code=201,
)
def create_referral(
    data: CreateReferral,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        visit = source_visit(
            db, context, data.source_visit_code
        )

        doctor, hospital = validate_target(
            db,
            data.target_doctor_id,
            data.target_hospital_id,
        )

        if (
            doctor.id == context.doctor.id
            and hospital.id == context.hospital.id
        ):
            raise ClinicalVisitConflict(
                "Use a follow-up for the same doctor and hospital."
            )

        now = utc_now()
        recommended = naive_utc(data.recommended_by)

        if recommended is not None and recommended < now:
            raise ClinicalVisitConflict(
                "Recommended date cannot be in the past."
            )

        item = Referral(
            referral_code=new_code("REF"),
            source_visit_id=visit.id,
            referred_by_doctor_id=context.doctor.id,
            target_doctor_id=doctor.id,
            target_hospital_id=hospital.id,
            target_specialization=doctor.specialization,
            referral_reason=data.referral_reason,
            clinical_summary=data.clinical_summary,
            priority=data.priority,
            status="pending",
            referred_at=now,
            recommended_by=recommended,
        )

        db.add(item)
        db.flush()

        return referral_response(db, item, context), item.id

    return transaction(
        db, request, response, context,
        AuditAction.REFERRAL_CREATED,
        "referral", operation,
    )


@router.get(
    "/referrals",
    response_model=list[ClinicalReferralResponse],
)
def list_referrals(
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    def operation():
        items = db.scalars(
            select(Referral)
            .join(
                HospitalVisit,
                Referral.source_visit_id == HospitalVisit.id,
            )
            .where(*care_scope(Referral, context))
            .order_by(
                Referral.referred_at.desc(),
                Referral.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        ).all()

        return [
            referral_response(db, item, context) for item in items
        ], None

    return transaction(
        db, request, response, context,
        AuditAction.REFERRAL_VIEWED,
        "referral", operation,
    )


@router.post(
    "/referrals/{referral_code}/transition",
    response_model=ClinicalReferralResponse,
)
def transition_referral(
    referral_code: str,
    data: ReferralTransition,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        item = get_care_item(
            db, context, Referral,
            Referral.referral_code,
            referral_code,
        )

        now = utc_now()

        if data.action == "accept":
            if not is_target(item, context):
                raise ClinicalVisitNotFound()

            if item.status != "pending":
                raise ClinicalVisitConflict(
                    "Only pending referrals can be accepted."
                )

            item.status = "accepted"
            item.accepted_at = now

        elif data.action == "decline":
            if not is_target(item, context):
                raise ClinicalVisitNotFound()

            if item.status != "pending" or not data.reason:
                raise ClinicalVisitConflict(
                    "Pending referral and reason required."
                )

            item.status = "declined"
            item.closure_reason = data.reason

        elif data.action == "cancel":
            if not is_source(item, context):
                raise ClinicalVisitNotFound()

            if (
                item.status not in (
                    "pending", "accepted", "scheduled"
                )
                or not data.reason
            ):
                raise ClinicalVisitConflict(
                    "Active referral and reason required."
                )

            ensure_no_active_appointment(
                db, Referral, item
            )

            item.status = "cancelled"
            item.closure_reason = data.reason

        elif data.action == "complete":
            if not is_target(item, context):
                raise ClinicalVisitNotFound()

            if (
                item.status not in ("accepted", "scheduled")
                or not data.reason
            ):
                raise ClinicalVisitConflict(
                    "Accepted referral and outcome required."
                )

            ensure_no_active_appointment(
                db, Referral, item
            )

            visit = completion_visit(
                db, context, item,
                data.completed_visit_code,
            )

            item.status = "completed"
            item.completed_at = now
            item.completed_visit_id = visit.id
            item.outcome_summary = data.reason

        item.updated_at = now
        db.flush()

        return referral_response(db, item, context), item.id

    actions = {
        "accept": AuditAction.REFERRAL_ACCEPTED,
        "decline": AuditAction.REFERRAL_DECLINED,
        "cancel": AuditAction.REFERRAL_CANCELLED,
        "complete": AuditAction.REFERRAL_COMPLETED,
    }

    return transaction(
        db, request, response, context,
        actions[data.action],
        "referral", operation,
    )


@router.post(
    "/follow-ups",
    response_model=ClinicalFollowUpResponse,
    status_code=201,
)
def create_follow_up(
    data: CreateFollowUp,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        visit = source_visit(
            db, context, data.source_visit_code
        )

        doctor, hospital = validate_target(
            db,
            data.target_doctor_id,
            data.target_hospital_id,
        )

        now = utc_now()
        due_at = naive_utc(data.due_at)

        if due_at <= now:
            raise ClinicalVisitConflict(
                "Follow-up due date must be in the future."
            )

        item = FollowUp(
            follow_up_code=new_code("FUP"),
            source_visit_id=visit.id,
            recommended_by_doctor_id=context.doctor.id,
            target_doctor_id=doctor.id,
            target_hospital_id=hospital.id,
            follow_up_type=data.follow_up_type,
            reason=data.reason,
            instructions=data.instructions,
            priority=data.priority,
            recommended_at=now,
            due_at=due_at,
            status="pending",
        )

        db.add(item)
        db.flush()

        return follow_up_response(db, item, context), item.id

    return transaction(
        db, request, response, context,
        AuditAction.FOLLOW_UP_CREATED,
        "follow_up", operation,
    )


@router.get(
    "/follow-ups",
    response_model=list[ClinicalFollowUpResponse],
)
def list_follow_ups(
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    def operation():
        items = db.scalars(
            select(FollowUp)
            .join(
                HospitalVisit,
                FollowUp.source_visit_id == HospitalVisit.id,
            )
            .where(*care_scope(FollowUp, context))
            .order_by(
                FollowUp.due_at.desc(),
                FollowUp.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        ).all()

        return [
            follow_up_response(db, item, context) for item in items
        ], None

    return transaction(
        db, request, response, context,
        AuditAction.FOLLOW_UP_VIEWED,
        "follow_up", operation,
    )


@router.post(
    "/follow-ups/{follow_up_code}/transition",
    response_model=ClinicalFollowUpResponse,
)
def transition_follow_up(
    follow_up_code: str,
    data: FollowUpTransition,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        item = get_care_item(
            db, context, FollowUp,
            FollowUp.follow_up_code,
            follow_up_code,
        )

        if item.status not in ("pending", "scheduled"):
            raise ClinicalVisitConflict(
                "Follow-up is already closed."
            )

        now = utc_now()

        if data.action == "cancel":
            if not is_source(item, context):
                raise ClinicalVisitNotFound()

            ensure_no_active_appointment(
                db, FollowUp, item
            )

            item.status = "cancelled"
            item.cancelled_at = now
            item.cancellation_reason = data.reason

        else:
            if not is_target(item, context):
                raise ClinicalVisitNotFound()

            ensure_no_active_appointment(
                db, FollowUp, item
            )

            visit = completion_visit(
                db, context, item,
                data.completed_visit_code,
            )

            item.status = "completed"
            item.completed_at = now
            item.completed_visit_id = visit.id
            item.outcome_summary = data.reason

        item.updated_at = now
        db.flush()

        return follow_up_response(db, item, context), item.id

    action = (
        AuditAction.FOLLOW_UP_CANCELLED
        if data.action == "cancel"
        else AuditAction.FOLLOW_UP_COMPLETED
    )

    return transaction(
        db, request, response, context,
        action, "follow_up", operation,
    )
