
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Query,
    Request,
    Response,
)

from app.dependencies.auth import (
    DatabaseSession,
    DoctorSession,
    permission_denied,
    record_security_denial,
)

from app.dependencies.patient_access import (
    AuthorizedPatientAccess,
)

from app.schemas.patient import (
    PatientProfileResponse,
    HospitalVisitResponse,
    MedicalRecordResponse,
    PrescriptionResponse,
    PrescriptionDetailResponse,
    LabReportResponse,
)

from app.schemas.patient_care import (
    AppointmentResponse,
    ReferralResponse,
    FollowUpResponse,
    VitalSignResponse,
    HealthTrendsResponse,
    PatientAllergyResponse,
)

from app.schemas.patient_workspace import (
    PatientWorkspaceResponse,
    MedicalTimelineResponse,
)

from app.services.patient_service import (
    get_patient_profile,
)

from app.services.patient_workspace_service import (
    PatientWorkspaceError,
    get_workspace_patient,
    get_patient_workspace,
)

from app.services.patient_access_service import (
    get_locked_access_grant,
)

from app.services.patient_clinical_service import (
    get_patient_visits,
    get_patient_visit,
    get_patient_medical_records,
    get_patient_medical_record,
    get_patient_prescriptions,
    get_patient_prescription,
    get_patient_lab_reports,
    get_patient_lab_report,
)

from app.services.patient_care_service import (
    get_patient_appointments,
    get_patient_referrals,
    get_patient_follow_ups,
    get_patient_vital_signs,
    get_patient_health_trends,
    get_patient_allergies,
)

from app.services.medical_timeline_service import (
    get_patient_medical_timeline,
)

from app.services.workspace_audit_service import (
    audit_workspace_access,
)


router = APIRouter(
    prefix="/api/doctor/patient-workspace/{grant_id}",
    tags=["Doctor Patient Workspace"],
)


Offset = Annotated[
    int,
    Query(ge=0, le=100000),
]

Limit = Annotated[
    int,
    Query(ge=1, le=100),
]

TrendLimit = Annotated[
    int,
    Query(ge=1, le=500),
]

RecordCode = Annotated[
    str,
    Path(min_length=1, max_length=30),
]


# ==================================================
# 1. COMMON WORKSPACE AUTHORIZATION
# ==================================================


def execute_workspace_read(
    *,
    db,
    request,
    response,
    session,
    grant,
    resource_type,
    fetcher,
    detail=False,
):

    response.headers["Cache-Control"] = "no-store"

    # Refresh and lock authorization before retrieval.
    locked_grant = get_locked_access_grant(
        db,
        session=session,
        grant_id=grant.id,
    )

    if locked_grant is None:
        db.rollback()

        record_security_denial(
            db,
            request,
            session=session,
            reason_code="unauthorized",
        )

        raise permission_denied()

    try:
        result = fetcher(locked_grant)

        if detail and result is None:
            raise HTTPException(
                status_code=404,
                detail="Record not found.",
                headers={
                    "Cache-Control": "no-store"
                },
            )

        audit_workspace_access(
            db,
            request=request,
            grant=locked_grant,
            resource_type=resource_type,
            resource_id=(
                locked_grant.patient_id
                if resource_type == "patient"
                else None
            ),
        )

        db.commit()

        return result

    except PatientWorkspaceError:
        db.rollback()
        raise permission_denied() from None

    except Exception:
        db.rollback()
        raise


# ==================================================
# 2. WORKSPACE OVERVIEW
# ==================================================


@router.get(
    "/overview",
    response_model=PatientWorkspaceResponse,
)
def workspace_overview(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="patient",
        fetcher=lambda access: get_patient_workspace(
            db,
            access,
        ),
    )


# ==================================================
# 3. PATIENT PROFILE
# ==================================================


@router.get(
    "/profile",
    response_model=PatientProfileResponse,
)
def workspace_profile(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="patient",
        fetcher=lambda access: get_patient_profile(
            get_workspace_patient(db, access)
        ),
    )


# ==================================================
# 4. HOSPITAL VISITS
# ==================================================


@router.get(
    "/visits",
    response_model=list[HospitalVisitResponse],
)
def workspace_visits(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="hospital_visit",
        fetcher=lambda access: get_patient_visits(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/visits/{visit_code}",
    response_model=HospitalVisitResponse,
)
def workspace_visit(
    visit_code: RecordCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="hospital_visit",
        fetcher=lambda access: get_patient_visit(
            db,
            access.patient_id,
            visit_code,
        ),
        detail=True,
    )


# ==================================================
# 5. MEDICAL RECORDS
# ==================================================


@router.get(
    "/medical-records",
    response_model=list[MedicalRecordResponse],
)
def workspace_medical_records(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="medical_record",
        fetcher=lambda access: get_patient_medical_records(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/medical-records/{record_code}",
    response_model=MedicalRecordResponse,
)
def workspace_medical_record(
    record_code: RecordCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="medical_record",
        fetcher=lambda access: get_patient_medical_record(
            db,
            access.patient_id,
            record_code,
        ),
        detail=True,
    )


# ==================================================
# 6. PRESCRIPTIONS
# ==================================================


@router.get(
    "/prescriptions",
    response_model=list[PrescriptionResponse],
)
def workspace_prescriptions(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="prescription",
        fetcher=lambda access: get_patient_prescriptions(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/prescriptions/{prescription_code}",
    response_model=PrescriptionDetailResponse,
)
def workspace_prescription(
    prescription_code: RecordCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="prescription",
        fetcher=lambda access: get_patient_prescription(
            db,
            access.patient_id,
            prescription_code,
        ),
        detail=True,
    )


# ==================================================
# 7. LABORATORY REPORTS
# ==================================================


@router.get(
    "/lab-reports",
    response_model=list[LabReportResponse],
)
def workspace_lab_reports(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="lab_report",
        fetcher=lambda access: get_patient_lab_reports(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/lab-reports/{report_code}",
    response_model=LabReportResponse,
)
def workspace_lab_report(
    report_code: RecordCode,
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="lab_report",
        fetcher=lambda access: get_patient_lab_report(
            db,
            access.patient_id,
            report_code,
        ),
        detail=True,
    )


# ==================================================
# 8. APPOINTMENTS
# ==================================================


@router.get(
    "/appointments",
    response_model=list[AppointmentResponse],
)
def workspace_appointments(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="appointment",
        fetcher=lambda access: get_patient_appointments(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


# ==================================================
# 9. REFERRALS
# ==================================================


@router.get(
    "/referrals",
    response_model=list[ReferralResponse],
)
def workspace_referrals(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="referral",
        fetcher=lambda access: get_patient_referrals(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


# ==================================================
# 10. FOLLOW-UPS
# ==================================================


@router.get(
    "/follow-ups",
    response_model=list[FollowUpResponse],
)
def workspace_follow_ups(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="follow_up",
        fetcher=lambda access: get_patient_follow_ups(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


# ==================================================
# 11. VITAL SIGNS
# ==================================================


@router.get(
    "/vital-signs",
    response_model=list[VitalSignResponse],
)
def workspace_vital_signs(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="vital_sign",
        fetcher=lambda access: get_patient_vital_signs(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


# ==================================================
# 12. HEALTH TRENDS
# ==================================================


@router.get(
    "/health-trends",
    response_model=HealthTrendsResponse,
)
def workspace_health_trends(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    limit: TrendLimit = 100,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="vital_sign",
        fetcher=lambda access: get_patient_health_trends(
            db,
            access.patient_id,
            limit=limit,
        ),
    )


# ==================================================
# 13. ALLERGIES
# ==================================================


@router.get(
    "/allergies",
    response_model=list[PatientAllergyResponse],
)
def workspace_allergies(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="patient_allergy",
        fetcher=lambda access: get_patient_allergies(
            db,
            access.patient_id,
            offset=offset,
            limit=limit,
        ),
    )


# ==================================================
# 14. MEDICAL TIMELINE
# ==================================================


@router.get(
    "/timeline",
    response_model=MedicalTimelineResponse,
)
def workspace_timeline(
    request: Request,
    response: Response,
    db: DatabaseSession,
    session: DoctorSession,
    grant: AuthorizedPatientAccess,
    offset: Offset = 0,
    limit: Limit = 20,
):
    return execute_workspace_read(
        db=db,
        request=request,
        response=response,
        session=session,
        grant=grant,
        resource_type="patient",
        fetcher=lambda access: get_patient_medical_timeline(
            db,
            get_workspace_patient(db, access),
            offset=offset,
            limit=limit,
        ),
    )
