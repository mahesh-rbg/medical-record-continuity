
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    CreatedAtMixin,
)


class RecordVersion(
    PrimaryKeyMixin,
    CreatedAtMixin,
    Base,
):
    __tablename__ = "record_versions"

    __table_args__ = (
        UniqueConstraint(
            "medical_record_id",
            "version_number",
            name="uq_record_versions_record_version",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="valid_version_number",
        ),
        CheckConstraint(
            """
            change_type IN (
                'created',
                'updated',
                'finalized',
                'amended',
                'archived',
                'restored'
            )
            """,
            name="valid_change_type",
        ),
        Index(
            "ix_record_versions_record_created",
            "medical_record_id",
            "created_at",
        ),
    )

    medical_record_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("medical_records.id"),
        nullable=False,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    changed_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    change_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    change_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    snapshot_data: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    snapshot_checksum: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    medical_record = relationship("MedicalRecord")

    changed_by_doctor = relationship("Doctor")
