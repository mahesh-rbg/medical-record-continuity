
from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import PrimaryKeyMixin, TimestampMixin


class DoctorHospital(PrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "doctor_hospitals"

    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "hospital_id",
            name="uq_doctor_hospitals_doctor_hospital",
        ),
        Index(
            "ix_doctor_hospitals_hospital_id",
            "hospital_id",
        ),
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

    department: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    designation: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    doctor = relationship("Doctor")

    hospital = relationship("Hospital")
