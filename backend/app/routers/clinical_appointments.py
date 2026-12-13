from typing import Literal

from fastapi import APIRouter, Query, Request, Response
from pydantic import AwareDatetime, Field
from sqlalchemy import select, or_

from app.database.mixins import utc_now
from app.dependencies.auth import DatabaseSession
from app.dependencies.clinical import AuthorizedClinicalAccess
from app.dependencies.csrf import CSRFProtectedSession

from app.models import Appointment, Referral, FollowUp

from app.schemas.patient_care import AppointmentResponse
from app.services.patient_care_service import build_response
from app.services.audit_service import AuditAction

from app.services.clinical_visit_service import (
    ClinicalVisitConflict,
    ClinicalVisitNotFound,
    get_clinical_visit,
)

from app.routers.clinical_care import (
    CareRequest,
    Text,
    naive_utc,
    new_code,
    transaction,
    get_care_item,
    is_target,
    completion_visit,
    ensure_no_active_appointment,
)


router = APIRouter(
    prefix="/api/doctor/clinical/{grant_id}",
    tags=["Clinical Appointments"],
)

ACTIVE_STATUSES = (
    "scheduled",
    "confirmed",
    "checked_in",
)


class CreateAppointment(CareRequest):
    appointment_type: Literal[
        "consultation", "referral", "follow_up"
    ] = "consultation"

    care_code: str | None = Field(
        default=None, max_length=30
    )

    appointment_reason: Text
    scheduled_start_at: AwareDatetime
    scheduled_end_at: AwareDatetime

    notes: str | None = Field(
        default=None, max_length=2000
    )


class AppointmentTransition(CareRequest):
    action: Literal[
        "confirm",
        "check_in",
        "complete",
        "cancel",
        "no_show",
    ]

    reason: Text | None = None

    completed_visit_code: str | None = Field(
        default=None, max_length=30
    )


class ClinicalAppointmentResponse(AppointmentResponse):
    referral_code: str | None = None
    follow_up_code: str | None = None
    completed_visit_code: str | None = None
    allowed_actions: list[str]


def appointment_actions(item):
    now = utc_now()

    if item.status == "scheduled":
        actions = ["confirm", "cancel"]

        if now >= item.scheduled_end_at:
            actions.append("no_show")

        return actions

    if item.status == "confirmed":
        actions = ["cancel"]

        if now >= item.scheduled_start_at:
            actions.append("check_in")

        if now >= item.scheduled_end_at:
            actions.append("no_show")

        return actions

    if item.status == "checked_in":
        return ["complete", "cancel"]

    return []


def serialize_appointment(item):
    return build_response(
        ClinicalAppointmentResponse,
        item,
        doctor_name=item.doctor.full_name,
        hospital_name=item.hospital.name,
        referral_code=(
            item.referral.referral_code
            if item.referral else None
        ),
        follow_up_code=(
            item.follow_up.follow_up_code
            if item.follow_up else None
        ),
        completed_visit_code=(
            item.completed_visit.visit_code
            if item.completed_visit else None
        ),
        allowed_actions=appointment_actions(item),
    )


def appointment_scope(context):
    return (
        Appointment.patient_id == context.patient.id,
        Appointment.doctor_id == context.doctor.id,
        Appointment.hospital_id == context.hospital.id,
    )


def resolve_care(db, context, data):
    if data.appointment_type == "consultation":
        if data.care_code is not None:
            raise ClinicalVisitConflict(
                "Consultation appointments cannot link care codes."
            )

        return None, None

    if not data.care_code:
        raise ClinicalVisitConflict(
            "A referral or follow-up code is required."
        )

    if data.appointment_type == "referral":
        item = get_care_item(
            db,
            context,
            Referral,
            Referral.referral_code,
            data.care_code,
        )

        if not is_target(item, context):
            raise ClinicalVisitNotFound()

        if item.status not in ("accepted", "scheduled"):
            raise ClinicalVisitConflict(
                "Referral must be accepted before scheduling."
            )

        ensure_no_active_appointment(db, Referral, item)

        return item, None

    item = get_care_item(
        db,
        context,
        FollowUp,
        FollowUp.follow_up_code,
        data.care_code,
    )

    if not is_target(item, context):
        raise ClinicalVisitNotFound()

    if item.status not in ("pending", "scheduled"):
        raise ClinicalVisitConflict(
            "Follow-up is already closed."
        )

    ensure_no_active_appointment(db, FollowUp, item)

    return None, item


@router.post(
    "/appointments",
    response_model=ClinicalAppointmentResponse,
    status_code=201,
)
def create_appointment(
    data: CreateAppointment,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        now = utc_now()

        start = naive_utc(
            data.scheduled_start_at
        ).replace(microsecond=0)

        end = naive_utc(
            data.scheduled_end_at
        ).replace(microsecond=0)

        if start <= now or end <= start:
            raise ClinicalVisitConflict(
                "Appointment must have a valid future time range."
            )

        if (end - start).total_seconds() > 28800:
            raise ClinicalVisitConflict(
                "Appointment cannot exceed eight hours."
            )

        referral, follow_up = resolve_care(
            db, context, data
        )

        conflict = db.scalar(
            select(Appointment.id)
            .where(
                Appointment.status.in_(ACTIVE_STATUSES),
                or_(
                    Appointment.patient_id == context.patient.id,
                    Appointment.doctor_id == context.doctor.id,
                ),
                Appointment.scheduled_start_at < end,
                Appointment.scheduled_end_at > start,
            )
            .limit(1)
            .with_for_update()
        )

        if conflict is not None:
            raise ClinicalVisitConflict(
                "Doctor or patient already has an overlapping appointment."
            )

        item = Appointment(
            appointment_code=new_code("APT"),
            patient_id=context.patient.id,
            doctor_id=context.doctor.id,
            hospital_id=context.hospital.id,
            scheduled_by_doctor_id=context.doctor.id,
            referral_id=referral.id if referral else None,
            follow_up_id=follow_up.id if follow_up else None,
            appointment_type=data.appointment_type,
            appointment_reason=data.appointment_reason,
            scheduled_start_at=start,
            scheduled_end_at=end,
            status="scheduled",
            notes=data.notes,
        )

        db.add(item)

        if referral:
            referral.status = "scheduled"
            referral.updated_at = now

        if follow_up:
            follow_up.status = "scheduled"
            follow_up.updated_at = now

        db.flush()

        return serialize_appointment(item), item.id

    return transaction(
        db, request, response, context,
        AuditAction.APPOINTMENT_CREATED,
        "appointment", operation,
    )


@router.get(
    "/appointments",
    response_model=list[ClinicalAppointmentResponse],
)
def list_appointments(
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    def operation():
        items = db.scalars(
            select(Appointment)
            .where(*appointment_scope(context))
            .order_by(
                Appointment.scheduled_start_at.desc(),
                Appointment.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        ).all()

        return [
            serialize_appointment(item)
            for item in items
        ], None

    return transaction(
        db, request, response, context,
        AuditAction.APPOINTMENT_VIEWED,
        "appointment", operation,
    )


@router.post(
    "/appointments/{appointment_code}/transition",
    response_model=ClinicalAppointmentResponse,
)
def transition_appointment(
    appointment_code: str,
    data: AppointmentTransition,
    request: Request,
    response: Response,
    db: DatabaseSession,
    context: AuthorizedClinicalAccess,
    csrf: CSRFProtectedSession,
):
    def operation():
        item = db.scalar(
            select(Appointment)
            .where(
                *appointment_scope(context),
                Appointment.appointment_code == appointment_code,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if item is None:
            raise ClinicalVisitNotFound()

        if data.action not in appointment_actions(item):
            raise ClinicalVisitConflict(
                "Invalid appointment status transition."
            )

        now = utc_now()

        referral = None
        follow_up = None

        if item.referral_id is not None:
            referral = db.scalar(
                select(Referral)
                .where(Referral.id == item.referral_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )

        if item.follow_up_id is not None:
            follow_up = db.scalar(
                select(FollowUp)
                .where(FollowUp.id == item.follow_up_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )

        care = referral or follow_up

        if data.action == "confirm":
            item.status = "confirmed"
            item.confirmed_at = now

        elif data.action == "check_in":
            item.status = "checked_in"
            item.checked_in_at = now

        elif data.action == "cancel":
            if not data.reason:
                raise ClinicalVisitConflict(
                    "Cancellation reason is required."
                )

            item.status = "cancelled"
            item.cancelled_at = now
            item.cancellation_reason = data.reason

        elif data.action == "no_show":
            item.status = "no_show"

        elif data.action == "complete":
            if not data.completed_visit_code:
                raise ClinicalVisitConflict(
                    "Completed consultation code is required."
                )

            if care is not None:
                if not is_target(care, context):
                    raise ClinicalVisitNotFound()

                if care.status != "scheduled":
                    raise ClinicalVisitConflict(
                        "Linked care recommendation is not scheduled."
                    )

                if not data.reason:
                    raise ClinicalVisitConflict(
                        "Clinical outcome is required."
                    )

                visit = completion_visit(
                    db,
                    context,
                    care,
                    data.completed_visit_code,
                )

            else:
                visit = get_clinical_visit(
                    db,
                    context=context,
                    visit_code=data.completed_visit_code,
                    lock=True,
                )

            if (
                visit.status != "completed"
                or visit.visit_date < item.created_at
                or visit.completed_at is None
                or visit.completed_at < item.checked_in_at
            ):
                raise ClinicalVisitConflict(
                    "Select a completed consultation associated with this appointment."
                )

            used = db.scalar(
                select(Appointment.id)
                .where(
                    Appointment.completed_visit_id == visit.id,
                    Appointment.id != item.id,
                )
                .limit(1)
                .with_for_update()
            )

            if used is not None:
                raise ClinicalVisitConflict(
                    "Consultation already belongs to another appointment."
                )

            item.status = "completed"
            item.completed_at = now
            item.completed_visit_id = visit.id

            if care is not None:
                care.status = "completed"
                care.completed_at = now
                care.completed_visit_id = visit.id
                care.outcome_summary = data.reason
                care.updated_at = now

        if data.action in ("cancel", "no_show"):
            if referral and referral.status == "scheduled":
                referral.status = "accepted"
                referral.updated_at = now

            if follow_up and follow_up.status == "scheduled":
                follow_up.status = "pending"
                follow_up.updated_at = now

        item.updated_at = now

        db.flush()

        return serialize_appointment(item), item.id

    actions = {
        "confirm": AuditAction.APPOINTMENT_CONFIRMED,
        "check_in": AuditAction.APPOINTMENT_CHECKED_IN,
        "complete": AuditAction.APPOINTMENT_COMPLETED,
        "cancel": AuditAction.APPOINTMENT_CANCELLED,
        "no_show": AuditAction.APPOINTMENT_NO_SHOW,
    }

    return transaction(
        db, request, response, context,
        actions[data.action],
        "appointment", operation,
    )
