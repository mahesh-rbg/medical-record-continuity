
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


class LabReport(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "lab_reports"

    __table_args__ = (
        CheckConstraint(
            """
            status IN (
                'ordered',
                'sample_collected',
                'processing',
                'completed',
                'cancelled'
            )
            """,
            name="valid_lab_status",
        ),
        CheckConstraint(
            "priority IN ('routine', 'urgent', 'stat')",
            name="valid_lab_priority",
        ),
        CheckConstraint(
            """
            result_flag IS NULL
            OR result_flag IN (
                'normal',
                'abnormal',
                'critical',
                'not_applicable'
            )
            """,
            name="valid_result_flag",
        ),
        CheckConstraint(
            """
            sample_collected_at IS NULL
            OR sample_collected_at >= ordered_at
            """,
            name="valid_sample_time",
        ),
        CheckConstraint(
            """
            reported_at IS NULL
            OR reported_at >= ordered_at
            """,
            name="valid_report_time",
        ),
        CheckConstraint(
            """
            (
                status = 'completed'
                AND reported_at IS NOT NULL
                AND reviewed_by_doctor_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND reported_at IS NULL
                AND reviewed_by_doctor_id IS NULL
            )
            """,
            name="valid_completion_state",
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
            "ix_lab_reports_visit_ordered",
            "visit_id",
            "ordered_at",
        ),
        Index(
            "ix_lab_reports_status",
            "status",
        ),
    )

    report_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    ordered_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    reviewed_by_doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
        index=True,
    )

    test_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    test_category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    laboratory_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    specimen_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    clinical_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        default="routine",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="ordered",
        nullable=False,
    )

    ordered_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    sample_collected_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    reported_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    result_value: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    result_unit: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    reference_range: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    result_flag: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    findings: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    interpretation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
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

    visit = relationship("HospitalVisit")

    ordered_by_doctor = relationship(
        "Doctor",
        foreign_keys=[ordered_by_doctor_id],
    )

    reviewed_by_doctor = relationship(
        "Doctor",
        foreign_keys=[reviewed_by_doctor_id],
    )
