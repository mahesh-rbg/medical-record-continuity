
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import PrimaryKeyMixin, CreatedAtMixin


class PatientAccessGrant(PrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "patient_access_grants"

    __table_args__ = (
        CheckConstraint(
            "verification_method IN ('dob', 'otp')",
            name="valid_verification_method",
        ),
        CheckConstraint(
            "(verification_method = 'dob' "
            "AND otp_verification_id IS NULL) OR "
            "(verification_method = 'otp' "
            "AND otp_verification_id IS NOT NULL)",
            name="valid_verification_reference",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="valid_grant_expiry",
        ),
        Index(
            "ix_patient_access_grants_doctor_patient",
            "doctor_id",
            "patient_id",
        ),
        Index(
            "ix_patient_access_grants_session_id",
            "session_id",
        ),
        Index(
            "ix_patient_access_grants_patient_id",
            "patient_id",
        ),
        Index(
            "ix_patient_access_grants_hospital_id",
            "hospital_id",
        ),
        Index(
            "ix_patient_access_grants_expires_at",
            "expires_at",
        ),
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

    session_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("sessions.id"),
        nullable=False,
    )

    otp_verification_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(
            "otp_verifications.id",
            
        ),
        unique=True,
        nullable=True,
    )

    verification_method: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    access_reason: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    revocation_reason: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    patient = relationship("Patient")

    doctor = relationship("Doctor")

    hospital = relationship("Hospital")

    session = relationship("Session")

    otp_verification = relationship("OTPVerification")
