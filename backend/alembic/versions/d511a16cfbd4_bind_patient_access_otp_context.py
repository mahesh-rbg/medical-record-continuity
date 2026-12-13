
"""Bind patient access OTP context.

Revision ID: d511a16cfbd4
Revises: 62bbca3388a8
Create Date: 2026-12-13 10:29:29.214626
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision: str = "d511a16cfbd4"

down_revision: Union[str, Sequence[str], None] = (
    "62bbca3388a8"
)

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


OLD_OTP_OWNER_CHECK = """
(
    purpose = 'patient_login'
    AND patient_id IS NOT NULL
    AND doctor_id IS NULL
    AND session_id IS NULL
)
OR
(
    purpose = 'doctor_login'
    AND doctor_id IS NOT NULL
    AND patient_id IS NULL
    AND session_id IS NULL
)
OR
(
    purpose = 'patient_access'
    AND patient_id IS NOT NULL
    AND doctor_id IS NOT NULL
    AND session_id IS NOT NULL
)
"""


NEW_OTP_OWNER_CHECK = """
(
    purpose = 'patient_login'
    AND patient_id IS NOT NULL
    AND doctor_id IS NULL
    AND session_id IS NULL
    AND hospital_id IS NULL
    AND access_reason IS NULL
)
OR
(
    purpose = 'doctor_login'
    AND doctor_id IS NOT NULL
    AND patient_id IS NULL
    AND session_id IS NULL
    AND hospital_id IS NULL
    AND access_reason IS NULL
)
OR
(
    purpose = 'patient_access'
    AND patient_id IS NOT NULL
    AND doctor_id IS NOT NULL
    AND session_id IS NOT NULL
    AND hospital_id IS NOT NULL
    AND access_reason IS NOT NULL
    AND CHAR_LENGTH(TRIM(access_reason)) >= 5
)
"""


def replace_otp_owner_constraint(
    condition: str,
) -> None:

    op.execute(
        sa.text(
            f"""
            ALTER TABLE otp_verifications
            DROP CHECK
                ck_otp_verifications_valid_otp_owner,
            ADD CONSTRAINT
                ck_otp_verifications_valid_otp_owner
            CHECK ({condition})
            """
        )
    )


def upgrade() -> None:
    """Upgrade schema."""

    connection = op.get_bind()

    existing_access_otps = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM otp_verifications
            WHERE purpose = 'patient_access'
            """
        )
    ).scalar_one()

    if existing_access_otps > 0:
        raise RuntimeError(
            "Migration blocked: existing patient access "
            "OTP records require context backfilling."
        )

    op.add_column(
        "otp_verifications",
        sa.Column(
            "hospital_id",
            sa.BigInteger(),
            nullable=True,
        ),
    )

    op.add_column(
        "otp_verifications",
        sa.Column(
            "access_reason",
            sa.String(length=500),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_otp_verifications_hospital_id",
        "otp_verifications",
        ["hospital_id"],
        unique=False,
    )

    op.create_foreign_key(
        op.f(
            "fk_otp_verifications_hospital_id_hospitals"
        ),
        "otp_verifications",
        "hospitals",
        ["hospital_id"],
        ["id"],
    )

    replace_otp_owner_constraint(
        NEW_OTP_OWNER_CHECK
    )

    op.alter_column(
        "patient_access_grants",
        "access_reason",
        existing_type=mysql.VARCHAR(
            collation="utf8mb4_unicode_ci",
            length=255,
        ),
        type_=mysql.VARCHAR(
            collation="utf8mb4_unicode_ci",
            length=500,
        ),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema without silent data loss."""

    connection = op.get_bind()

    existing_access_otps = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM otp_verifications
            WHERE purpose = 'patient_access'
            """
        )
    ).scalar_one()

    long_access_reasons = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM patient_access_grants
            WHERE CHAR_LENGTH(access_reason) > 255
            """
        )
    ).scalar_one()

    if existing_access_otps > 0:
        raise RuntimeError(
            "Downgrade blocked: patient access OTP "
            "context would be lost."
        )

    if long_access_reasons > 0:
        raise RuntimeError(
            "Downgrade blocked: access reasons longer "
            "than 255 characters would be truncated."
        )

    replace_otp_owner_constraint(
        OLD_OTP_OWNER_CHECK
    )

    op.alter_column(
        "patient_access_grants",
        "access_reason",
        existing_type=mysql.VARCHAR(
            collation="utf8mb4_unicode_ci",
            length=500,
        ),
        type_=mysql.VARCHAR(
            collation="utf8mb4_unicode_ci",
            length=255,
        ),
        existing_nullable=False,
    )

    op.drop_constraint(
        op.f(
            "fk_otp_verifications_hospital_id_hospitals"
        ),
        "otp_verifications",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_otp_verifications_hospital_id",
        table_name="otp_verifications",
    )

    op.drop_column(
        "otp_verifications",
        "access_reason",
    )

    op.drop_column(
        "otp_verifications",
        "hospital_id",
    )
