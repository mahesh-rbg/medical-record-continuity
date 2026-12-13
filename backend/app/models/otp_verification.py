
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import PrimaryKeyMixin, CreatedAtMixin


class OTPVerification(PrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "otp_verifications"

    __table_args__ = (
        CheckConstraint(
            "(purpose = 'patient_login' "
            "AND patient_id IS NOT NULL "
            "AND doctor_id IS NULL "
            "AND session_id IS NULL "
            "AND hospital_id IS NULL "
            "AND access_reason IS NULL) OR "
            "(purpose = 'doctor_login' "
            "AND doctor_id IS NOT NULL "
            "AND patient_id IS NULL "
            "AND session_id IS NULL "
            "AND hospital_id IS NULL "
            "AND access_reason IS NULL) OR "
            "(purpose = 'patient_access' "
            "AND patient_id IS NOT NULL "
            "AND doctor_id IS NOT NULL "
            "AND session_id IS NOT NULL "
            "AND hospital_id IS NOT NULL "
            "AND access_reason IS NOT NULL "
            "AND CHAR_LENGTH(TRIM(access_reason)) >= 5)",
            name="valid_otp_owner",
        ),
        CheckConstraint(
            "attempt_count >= 0 AND max_attempts > 0 "
            "AND attempt_count <= max_attempts",
            name="valid_otp_attempts",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="valid_otp_expiry",
        ),
        Index("ix_otp_verifications_patient_id", "patient_id"),
        Index("ix_otp_verifications_doctor_id", "doctor_id"),
        Index("ix_otp_verifications_session_id", "session_id"),
        Index("ix_otp_verifications_hospital_id", "hospital_id"),
        Index("ix_otp_verifications_expires_at", "expires_at"),
    )

    challenge_id: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    otp_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    purpose: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    patient_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("patients.id"),
        nullable=True,
    )

    doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
    )

    session_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sessions.id"),
        nullable=True,
    )

    hospital_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospitals.id"),
        nullable=True,
    )

    access_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    attempt_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    consumed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    invalidated_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    patient = relationship("Patient")

    doctor = relationship("Doctor")

    session = relationship("Session")

    hospital = relationship("Hospital")
