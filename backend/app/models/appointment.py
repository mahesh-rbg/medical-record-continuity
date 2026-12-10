
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    TimestampMixin,
)


class Appointment(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "appointments"

    __table_args__ = (
        ForeignKeyConstraint(
            ["doctor_id", "hospital_id"],
            [
                "doctor_hospitals.doctor_id",
                "doctor_hospitals.hospital_id",
            ],
            name="fk_appointments_doctor_affiliation",
            
        ),
        CheckConstraint(
            """
            appointment_type IN (
                'consultation',
                'referral',
                'follow_up'
            )
            """,
            name="valid_appointment_type",
        ),
        CheckConstraint(
            """
            status IN (
                'scheduled',
                'confirmed',
                'checked_in',
                'completed',
                'cancelled',
                'no_show'
            )
            """,
            name="valid_appointment_status",
        ),
        CheckConstraint(
            """
            (
                appointment_type = 'referral'
                AND referral_id IS NOT NULL
                AND follow_up_id IS NULL
            )
            OR
            (
                appointment_type = 'follow_up'
                AND follow_up_id IS NOT NULL
                AND referral_id IS NULL
            )
            OR
            (
                appointment_type = 'consultation'
                AND referral_id IS NULL
                AND follow_up_id IS NULL
            )
            """,
            name="valid_appointment_source",
        ),
        CheckConstraint(
            "scheduled_end_at > scheduled_start_at",
            name="valid_appointment_time",
        ),
        CheckConstraint(
            """
            (
                status = 'completed'
                AND completed_at IS NOT NULL
                AND completed_visit_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND completed_at IS NULL
                AND completed_visit_id IS NULL
            )
            """,
            name="valid_appointment_completion",
        ),
        CheckConstraint(
            """
            (
                status = 'cancelled'
                AND cancelled_at IS NOT NULL
                AND cancellation_reason IS NOT NULL
            )
            OR
            (
                status != 'cancelled'
                AND cancelled_at IS NULL
                AND cancellation_reason IS NULL
            )
            """,
            name="valid_appointment_cancellation",
        ),
        Index(
            "ix_appointments_patient_schedule",
            "patient_id",
            "scheduled_start_at",
        ),
        Index(
            "ix_appointments_doctor_schedule",
            "doctor_id",
            "scheduled_start_at",
        ),
        Index(
            "ix_appointments_status_schedule",
            "status",
            "scheduled_start_at",
        ),
    )

    appointment_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    patient_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("patients.id"),
        nullable=False,
    )

    doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
    )

    hospital_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospitals.id"),
        nullable=False,
        index=True,
    )

    scheduled_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    referral_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("referrals.id"),
        nullable=True,
        index=True,
    )

    follow_up_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("follow_ups.id"),
        nullable=True,
        index=True,
    )

    appointment_type: Mapped[str] = mapped_column(
        String(20),
        default="consultation",
        nullable=False,
    )

    appointment_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    scheduled_start_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    scheduled_end_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="scheduled",
        nullable=False,
    )

    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    checked_in_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_visit_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        unique=True,
        nullable=True,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    patient = relationship("Patient")

    doctor = relationship(
        "Doctor",
        foreign_keys=[doctor_id],
    )

    scheduled_by_doctor = relationship(
        "Doctor",
        foreign_keys=[scheduled_by_doctor_id],
    )

    hospital = relationship(
        "Hospital",
        foreign_keys=[hospital_id],
    )

    referral = relationship("Referral")

    follow_up = relationship("FollowUp")

    completed_visit = relationship("HospitalVisit")
