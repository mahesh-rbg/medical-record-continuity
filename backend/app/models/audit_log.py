
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    CreatedAtMixin,
)


class AuditLog(
    PrimaryKeyMixin,
    CreatedAtMixin,
    Base,
):
    __tablename__ = "audit_logs"

    __table_args__ = (
        CheckConstraint(
            """
            (
                actor_type = 'patient'
                AND actor_patient_id IS NOT NULL
                AND actor_doctor_id IS NULL
            )
            OR
            (
                actor_type = 'doctor'
                AND actor_doctor_id IS NOT NULL
                AND actor_patient_id IS NULL
            )
            OR
            (
                actor_type IN ('system', 'anonymous')
                AND actor_patient_id IS NULL
                AND actor_doctor_id IS NULL
            )
            """,
            name="valid_audit_actor",
        ),
        CheckConstraint(
            """
            outcome IN (
                'success',
                'failure',
                'denied'
            )
            """,
            name="valid_audit_outcome",
        ),
        Index(
            "ix_audit_logs_patient_created",
            "target_patient_id",
            "created_at",
        ),
        Index(
            "ix_audit_logs_doctor_created",
            "actor_doctor_id",
            "created_at",
        ),
        Index(
            "ix_audit_logs_action_created",
            "action",
            "created_at",
        ),
        Index(
            "ix_audit_logs_resource",
            "resource_type",
            "resource_id",
        ),
    )

    actor_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    actor_patient_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("patients.id"),
        nullable=True,
        index=True,
    )

    actor_doctor_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=True,
    )

    target_patient_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("patients.id"),
        nullable=True,
    )

    hospital_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("hospitals.id"),
        nullable=True,
        index=True,
    )

    session_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("sessions.id"),
        nullable=True,
        index=True,
    )

    access_grant_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(
            "patient_access_grants.id",
            
        ),
        nullable=True,
        index=True,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    resource_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    resource_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    outcome: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True,
    )

    user_agent: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    request_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    event_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    actor_patient = relationship(
        "Patient",
        foreign_keys=[actor_patient_id],
    )

    actor_doctor = relationship("Doctor")

    target_patient = relationship(
        "Patient",
        foreign_keys=[target_patient_id],
    )

    hospital = relationship("Hospital")

    session = relationship("Session")

    access_grant = relationship("PatientAccessGrant")
