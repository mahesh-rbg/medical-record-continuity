
from datetime import date

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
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
)


class PatientAllergy(
    PrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "patient_allergies"

    __table_args__ = (
        CheckConstraint(
            """
            allergy_type IN (
                'medication',
                'food',
                'environmental',
                'other',
                'unknown'
            )
            """,
            name="valid_allergy_type",
        ),
        CheckConstraint(
            "severity IN ('mild', 'moderate', 'severe', 'unknown')",
            name="valid_severity",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'entered_in_error')",
            name="valid_allergy_status",
        ),
        Index(
            "ix_patient_allergies_patient_status",
            "patient_id",
            "status",
        ),
    )

    patient_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("patients.id"),
        nullable=False,
    )

    recorded_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    source_visit_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=True,
        index=True,
    )

    allergen: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    allergy_type: Mapped[str] = mapped_column(
        String(30),
        default="unknown",
        nullable=False,
    )

    reaction: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        default="unknown",
        nullable=False,
    )

    onset_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    patient = relationship("Patient")

    recorded_by_doctor = relationship("Doctor")

    source_visit = relationship("HospitalVisit")
