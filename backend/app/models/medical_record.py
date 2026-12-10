
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    TimestampMixin,
    ArchiveMixin,
)


class MedicalRecord(
    PrimaryKeyMixin,
    TimestampMixin,
    ArchiveMixin,
    Base,
):
    __tablename__ = "medical_records"

    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'finalized', 'amended')",
            name="valid_record_status",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="valid_version_number",
        ),
        CheckConstraint(
            """
            (
                status = 'draft'
                AND finalized_at IS NULL
                AND finalized_by_doctor_id IS NULL
            )
            OR
            (
                status IN ('finalized', 'amended')
                AND finalized_at IS NOT NULL
                AND finalized_by_doctor_id IS NOT NULL
            )
            """,
            name="valid_finalization",
        ),
        CheckConstraint(
            """
            (is_archived = 0 AND archived_at IS NULL)
            OR
            (is_archived = 1 AND archived_at IS NOT NULL)
            """,
            name="valid_archive_state",
        ),
        Index(
            "ix_medical_records_status",
            "status",
        ),
    )

    record_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        unique=True,
        nullable=False,
    )

    symptoms: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    symptom_duration: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    medical_history: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    allergy_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    current_medications: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    physical_examination: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    provisional_diagnosis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    final_diagnosis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    diagnosis_code: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    treatment_plan: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    clinical_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    patient_instructions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    finalized_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    finalized_by_doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
        index=True,
    )

    visit = relationship("HospitalVisit")

    finalized_by_doctor = relationship("Doctor")
