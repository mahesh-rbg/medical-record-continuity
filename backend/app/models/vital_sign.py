
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    CreatedAtMixin,
    utc_now,
)


class VitalSign(PrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "vital_signs"

    __table_args__ = (
        CheckConstraint(
            "height_cm > 0",
            name="valid_height",
        ),
        CheckConstraint(
            "weight_kg > 0",
            name="valid_weight",
        ),
        CheckConstraint(
            "systolic_bp > 0",
            name="valid_systolic_bp",
        ),
        CheckConstraint(
            "diastolic_bp >= 0",
            name="valid_diastolic_bp",
        ),
        CheckConstraint(
            "pulse_rate >= 0",
            name="valid_pulse_rate",
        ),
        CheckConstraint(
            "spo2_percent BETWEEN 0 AND 100",
            name="valid_spo2",
        ),
        CheckConstraint(
            "respiratory_rate >= 0",
            name="valid_respiratory_rate",
        ),
        CheckConstraint(
            "blood_glucose_mg_dl >= 0",
            name="valid_blood_glucose",
        ),
        CheckConstraint(
            "pain_score BETWEEN 0 AND 10",
            name="valid_pain_score",
        ),
        Index(
            "ix_vital_signs_visit_measured_at",
            "visit_id",
            "measured_at",
        ),
    )

    visit_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("hospital_visits.id"),
        nullable=False,
    )

    measured_by_doctor_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("doctors.id"),
        nullable=False,
        index=True,
    )

    measured_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        nullable=False,
    )

    height_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    temperature_c: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 2),
        nullable=True,
    )

    systolic_bp: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    diastolic_bp: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    pulse_rate: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    spo2_percent: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    respiratory_rate: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    blood_glucose_mg_dl: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    pain_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    visit = relationship("HospitalVisit")

    measured_by_doctor = relationship("Doctor")

    @property
    def bmi(self) -> Decimal | None:
        if (
            self.height_cm is None
            or self.weight_kg is None
            or self.height_cm <= 0
        ):
            return None

        height_m = Decimal(str(self.height_cm)) / Decimal("100")
        weight = Decimal(str(self.weight_kg))

        return (
            weight / (height_m ** 2)
        ).quantize(Decimal("0.01"))
