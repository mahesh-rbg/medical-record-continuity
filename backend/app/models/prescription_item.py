
from datetime import date

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import (
    PrimaryKeyMixin,
    TimestampMixin,
)


class PrescriptionItem(
    PrimaryKeyMixin,
    TimestampMixin,
    Base,
):
    __tablename__ = "prescription_items"

    __table_args__ = (
        UniqueConstraint(
            "prescription_id",
            "line_number",
            name="uq_prescription_items_prescription_line",
        ),
        CheckConstraint(
            "line_number >= 1",
            name="valid_line_number",
        ),
        CheckConstraint(
            "duration_days IS NULL OR duration_days > 0",
            name="valid_duration",
        ),
        CheckConstraint(
            "quantity IS NULL OR quantity > 0",
            name="valid_quantity",
        ),
        CheckConstraint(
            """
            end_date IS NULL
            OR start_date IS NULL
            OR end_date >= start_date
            """,
            name="valid_medication_dates",
        ),
    )

    prescription_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("prescriptions.id"),
        nullable=False,
    )

    line_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    medicine_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    generic_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    strength: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    dosage_form: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    dose: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    frequency: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    route: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    duration_days: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    quantity: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    quantity_unit: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    instructions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    prescription = relationship(
        "Prescription",
        back_populates="items",
    )
