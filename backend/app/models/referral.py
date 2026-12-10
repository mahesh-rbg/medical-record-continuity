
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


class Referral(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "referrals"

    __table_args__ = (
        ForeignKeyConstraint(
            ["target_doctor_id", "target_hospital_id"],
            [
                "doctor_hospitals.doctor_id",
                "doctor_hospitals.hospital_id",
            ],
            name="fk_referrals_target_affiliation",
            
        ),
        CheckConstraint(
            """
            status IN (
                'pending',
                'accepted',
                'scheduled',
                'completed',
                'declined',
                'cancelled'
            )
            """,
            name="valid_referral_status",
        ),
        CheckConstraint(
            "priority IN ('routine', 'urgent', 'emergency')",
            name="valid_referral_priority",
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
            status NOT IN ('accepted', 'scheduled', 'completed')
            OR (
                target_doctor_id IS NOT NULL
                AND target_hospital_id IS NOT NULL
                AND accepted_at IS NOT NULL
            )
            """,
            name="valid_referral_acceptance",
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
            name="valid_referral_completion",
        ),
        CheckConstraint(
            """
            status NOT IN ('declined', 'cancelled')
            OR closure_reason IS NOT NULL
            """,
            name="valid_referral_closure",
        ),
        CheckConstraint(
            "completed_visit_id IS NULL "
            "OR completed_visit_id != source_visit_id",
            name="valid_completed_visit",
        ),
        CheckConstraint(
            "recommended_by IS NULL OR recommended_by >= referred_at",
            name="valid_recommended_date",
        ),
        Index(
            "ix_referrals_source_visit_id",
            "source_visit_id",
        ),
        Index(
            "ix_referrals_target_status",
            "target_doctor_id",
            "status",
        ),
        Index(
            "ix_referrals_status_priority",
            "status",
            "priority",
        ),
    )

    referral_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    source_visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    referred_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    target_doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
    )

    target_hospital_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospitals.id"),
        nullable=True,
        index=True,
    )

    target_specialization: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    referral_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    clinical_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        default="routine",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )

    referred_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    recommended_by: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    accepted_at: Mapped[datetime | None] = mapped_column(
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
        nullable=True,
        index=True,
    )

    outcome_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    closure_reason: Mapped[str | None] = mapped_column(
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

    referred_by_doctor = relationship(
        "Doctor",
        foreign_keys=[referred_by_doctor_id],
    )

    target_doctor = relationship(
        "Doctor",
        foreign_keys=[target_doctor_id],
    )

    target_hospital = relationship(
        "Hospital",
        foreign_keys=[target_hospital_id],
    )
