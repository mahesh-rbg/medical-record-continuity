
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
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


class Prescription(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "prescriptions"

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'issued', 'cancelled')",
            name="valid_prescription_status",
        ),
        CheckConstraint(
            """
            (status = 'draft' AND issued_at IS NULL)
            OR
            (status = 'issued' AND issued_at IS NOT NULL)
            OR
            (status = 'cancelled')
            """,
            name="valid_issue_state",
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
            name="valid_cancellation_state",
        ),
        Index(
            "ix_prescriptions_visit_date",
            "visit_id",
            "prescription_date",
        ),
        Index(
            "ix_prescriptions_status",
            "status",
        ),
    )

    prescription_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    prescribed_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    prescription_date: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    general_instructions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False,
    )

    issued_at: Mapped[datetime | None] = mapped_column(
        DateTime,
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

    visit = relationship("HospitalVisit")

    prescribed_by_doctor = relationship("Doctor")

    items = relationship(
        "PrescriptionItem",
        back_populates="prescription",
        passive_deletes="all",
    )
