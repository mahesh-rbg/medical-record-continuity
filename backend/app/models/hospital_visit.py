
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


class HospitalVisit(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "hospital_visits"

    __table_args__ = (
        ForeignKeyConstraint(
            ["doctor_id", "hospital_id"],
            [
                "doctor_hospitals.doctor_id",
                "doctor_hospitals.hospital_id",
            ],
            name="fk_hospital_visits_doctor_affiliation",
            
        ),
        CheckConstraint(
            "visit_type IN "
            "('outpatient', 'inpatient', 'emergency', 'follow_up')",
            name="valid_visit_type",
        ),
        CheckConstraint(
            "status IN "
            "('in_progress', 'completed', 'cancelled')",
            name="valid_visit_status",
        ),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= visit_date",
            name="valid_completion_time",
        ),
        CheckConstraint(
            """
            (status = 'completed' AND completed_at IS NOT NULL)
            OR
            (status != 'completed' AND completed_at IS NULL)
            """,
            name="valid_completion_status",
        ),
        Index(
            "ix_hospital_visits_patient_date",
            "patient_id",
            "visit_date",
        ),
        Index(
            "ix_hospital_visits_doctor_id",
            "doctor_id",
        ),
        Index(
            "ix_hospital_visits_hospital_id",
            "hospital_id",
        ),
        Index(
            "ix_hospital_visits_status",
            "status",
        ),
    )

    visit_code: Mapped[str] = mapped_column(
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
    )

    visit_date: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    visit_type: Mapped[str] = mapped_column(
        String(20),
        default="outpatient",
        nullable=False,
    )

    chief_complaint: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="in_progress",
        nullable=False,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    patient = relationship("Patient")

    doctor = relationship(
        "Doctor",
        foreign_keys=[doctor_id],
    )

    hospital = relationship(
        "Hospital",
        foreign_keys=[hospital_id],
    )
