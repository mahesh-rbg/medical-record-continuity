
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
    ArchiveMixin,
    utc_now,
)


class MedicalDocument(
    PrimaryKeyMixin,
    TimestampMixin,
    ArchiveMixin,
    Base,
):
    __tablename__ = "medical_documents"

    __table_args__ = (
        CheckConstraint(
            """
            document_type IN (
                'medical_report',
                'lab_report',
                'prescription',
                'diagnostic_image',
                'discharge_summary',
                'referral_letter',
                'other'
            )
            """,
            name="valid_document_type",
        ),
        CheckConstraint(
            "file_size_bytes > 0",
            name="valid_file_size",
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
            "ix_medical_documents_visit_type",
            "visit_id",
            "document_type",
        ),
        Index(
            "ix_medical_documents_uploaded_at",
            "uploaded_at",
        ),
    )

    document_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    medical_record_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("medical_records.id"),
        nullable=True,
        index=True,
    )

    lab_report_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("lab_reports.id"),
        nullable=True,
        index=True,
    )

    prescription_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("prescriptions.id"),
        nullable=True,
        index=True,
    )

    uploaded_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    document_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    stored_filename: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    storage_path: Mapped[str] = mapped_column(
        String(500),
        unique=True,
        nullable=False,
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    checksum_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    archive_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    visit = relationship("HospitalVisit")

    medical_record = relationship("MedicalRecord")

    lab_report = relationship("LabReport")

    prescription = relationship("Prescription")

    uploaded_by_doctor = relationship("Doctor")
