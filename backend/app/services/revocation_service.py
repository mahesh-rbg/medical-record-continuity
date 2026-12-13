
from sqlalchemy import select

from app.database.mixins import utc_now

from app.models import (
    OTPVerification,
    PatientAccessGrant,
)

from app.services.session_service import (
    lock_session,
    revoke_session,
)


def revoke_patient_grant(
    db,
    *,
    session,
    grant_id,
):
    session = lock_session(db, session)

    grant = db.scalar(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.id == grant_id,
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.doctor_id == session.doctor_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if grant is None:
        return None

    if grant.revoked_at is None:
        grant.revoked_at = utc_now()
        grant.revocation_reason = "Revoked by doctor"

    db.flush()

    return grant


def revoke_all_patient_grants(
    db,
    *,
    session,
    reason="Revoked by doctor",
):
    session = lock_session(db, session)

    now = utc_now()

    challenges = db.scalars(
        select(OTPVerification)
        .where(
            OTPVerification.session_id == session.id,
            OTPVerification.purpose == "patient_access",
            OTPVerification.consumed_at.is_(None),
            OTPVerification.invalidated_at.is_(None),
        )
        .order_by(OTPVerification.id.asc())
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()

    for challenge in challenges:
        challenge.invalidated_at = now

    grants = db.scalars(
        select(PatientAccessGrant)
        .where(
            PatientAccessGrant.session_id == session.id,
            PatientAccessGrant.revoked_at.is_(None),
        )
        .order_by(PatientAccessGrant.id.asc())
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()

    for grant in grants:
        grant.revoked_at = now
        grant.revocation_reason = reason

    db.flush()

    return grants


def terminate_session(
    db,
    *,
    session,
):
    session = lock_session(db, session)

    grants = revoke_all_patient_grants(
        db,
        session=session,
        reason="User logout",
    )

    revoke_session(
        db,
        session,
        reason="User logout",
    )

    db.flush()

    return grants
