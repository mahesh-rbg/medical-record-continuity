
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
    utc_now,
)


class FollowUp(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "follow_ups"

    __table_args__ = (
        ForeignKeyConstraint(
            ["target_doctor_id", "target_hospital_id"],
            [
                "doctor_hospitals.doctor_id",
                "doctor_hospitals.hospital_id",
            ],
            name="fk_follow_ups_target_affiliation",
            
        ),
        CheckConstraint(
            """
            follow_up_type IN (
                'treatment_review',
                'lab_result_review',
                'medication_review',
                'post_procedure',
                'chronic_care',
                'general'
            )
            """,
            name="valid_follow_up_type",
        ),
        CheckConstraint(
            "priority IN ('routine', 'urgent')",
            name="valid_follow_up_priority",
        ),
        CheckConstraint(
            """
            status IN (
                'pending',
                'scheduled',
                'completed',
                'cancelled'
            )
            """,
            name="valid_follow_up_status",
        ),
        CheckConstraint(
            "due_at >= recommended_at",
            name="valid_follow_up_due_date",
        ),
        CheckConstraint(
            """
            target_doctor_id IS NULL
            OR target_hospital_id IS NOT NULL
            """,
            name="valid_target_affiliation",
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
            name="valid_follow_up_completion",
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
            name="valid_follow_up_cancellation",
        ),
        CheckConstraint(
            "completed_visit_id IS NULL "
            "OR completed_visit_id != source_visit_id",
            name="valid_completed_visit",
        ),
        Index(
            "ix_follow_ups_source_visit_id",
            "source_visit_id",
        ),
        Index(
            "ix_follow_ups_status_due",
            "status",
            "due_at",
        ),
    )

    follow_up_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    source_visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    recommended_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    target_doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
        index=True,
    )

    target_hospital_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospitals.id"),
        nullable=True,
        index=True,
    )

    follow_up_type: Mapped[str] = mapped_column(
        String(30),
        default="general",
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    instructions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        default="routine",
        nullable=False,
    )

    recommended_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    due_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_visit_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=True,
        index=True,
    )

    outcome_summary: Mapped[str | None] = mapped_column(
        Text,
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

    source_visit = relationship(
        "HospitalVisit",
        foreign_keys=[source_visit_id],
    )

    completed_visit = relationship(
        "HospitalVisit",
        foreign_keys=[completed_visit_id],
    )

    recommended_by_doctor = relationship(
        "Doctor",
        foreign_keys=[recommended_by_doctor_id],
    )

    target_doctor = relationship(
        "Doctor",
        foreign_keys=[target_doctor_id],
    )

    target_hospital = relationship(
        "Hospital",
        foreign_keys=[target_hospital_id],
    )

    @property
    def is_overdue(self) -> bool:
        return (
            self.status in ("pending", "scheduled")
            and self.due_at is not None
            and self.due_at < utc_now()
        )

    @property
    def display_status(self) -> str:
        if self.is_overdue:
            return "overdue"

        return self.status
