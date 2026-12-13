
from typing import Annotated

from fastapi import Depends, Path, Request

from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
    permission_denied,
    record_security_denial,
)
from app.models import PatientAccessGrant
from app.services.patient_access_service import (
    get_active_access_grant,
)


def require_patient_access(
    grant_id: Annotated[
        int,
        Path(gt=0, le=9223372036854775807),
    ],
    request: Request,
    db: DatabaseSession,
    session: DoctorSession,
) -> PatientAccessGrant:

    grant = get_active_access_grant(
        db,
        session=session,
        grant_id=grant_id,
    )

    if grant is None:
        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    return grant


AuthorizedPatientAccess = Annotated[
    PatientAccessGrant,
    Depends(require_patient_access),
]
