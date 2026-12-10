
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


class Session(PrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "sessions"

    __table_args__ = (
        CheckConstraint(
            "(role = 'patient' AND patient_id IS NOT NULL "
            "AND doctor_id IS NULL) OR "
            "(role = 'doctor' AND doctor_id IS NOT NULL "
            "AND patient_id IS NULL)",
            name="valid_session_owner",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="valid_session_expiry",
        ),
        Index("ix_sessions_patient_id", "patient_id"),
        Index("ix_sessions_doctor_id", "doctor_id"),
        Index("ix_sessions_expires_at", "expires_at"),
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    csrf_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(20),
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

    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    last_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True,
    )

    user_agent: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    patient = relationship("Patient")

    doctor = relationship("Doctor")
