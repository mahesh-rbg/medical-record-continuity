
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Query,
    Response,
)

from app.dependencies.auth import (
    CurrentPatient,
    DatabaseSession,
)

from app.schemas.patient import (
    HospitalVisitResponse,
    MedicalRecordResponse,
    PrescriptionResponse,
    PrescriptionDetailResponse,
    LabReportResponse,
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


router = APIRouter(
    prefix="/api/patient",
    tags=["Patient Clinical Records"],
)


RecordCode = Annotated[
    str,
    Path(min_length=1, max_length=30),
]

PageOffset = Annotated[
    int,
    Query(ge=0, le=100000),
]

PageLimit = Annotated[
    int,
    Query(ge=1, le=100),
]


def record_not_found():
    return HTTPException(
        status_code=404,
        detail="Record not found.",
        headers={
            "Cache-Control": "no-store",
        },
    )


# -----------------------------------------
# Hospital visits
# -----------------------------------------

@router.get(
    "/visits",
    response_model=list[HospitalVisitResponse],
)
def read_patient_visits(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_visits(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/visits/{visit_code}",
    response_model=HospitalVisitResponse,
)
def read_patient_visit(
    visit_code: RecordCode,
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    result = get_patient_visit(
        db,
        patient.id,
        visit_code,
    )

    if result is None:
        raise record_not_found()

    return result


# -----------------------------------------
# Medical records
# -----------------------------------------

@router.get(
    "/medical-records",
    response_model=list[MedicalRecordResponse],
)
def read_patient_medical_records(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_medical_records(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/medical-records/{record_code}",
    response_model=MedicalRecordResponse,
)
def read_patient_medical_record(
    record_code: RecordCode,
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    result = get_patient_medical_record(
        db,
        patient.id,
        record_code,
    )

    if result is None:
        raise record_not_found()

    return result


# -----------------------------------------
# Prescriptions
# -----------------------------------------

@router.get(
    "/prescriptions",
    response_model=list[PrescriptionResponse],
)
def read_patient_prescriptions(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_prescriptions(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/prescriptions/{prescription_code}",
    response_model=PrescriptionDetailResponse,
)
def read_patient_prescription(
    prescription_code: RecordCode,
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    result = get_patient_prescription(
        db,
        patient.id,
        prescription_code,
    )

    if result is None:
        raise record_not_found()

    return result


# -----------------------------------------
# Laboratory reports
# -----------------------------------------

@router.get(
    "/lab-reports",
    response_model=list[LabReportResponse],
)
def read_patient_lab_reports(
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
    offset: PageOffset = 0,
    limit: PageLimit = 20,
):
    response.headers["Cache-Control"] = "no-store"

    return get_patient_lab_reports(
        db,
        patient.id,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/lab-reports/{report_code}",
    response_model=LabReportResponse,
)
def read_patient_lab_report(
    report_code: RecordCode,
    response: Response,
    db: DatabaseSession,
    patient: CurrentPatient,
):
    response.headers["Cache-Control"] = "no-store"

    result = get_patient_lab_report(
        db,
        patient.id,
        report_code,
    )

    if result is None:
        raise record_not_found()

    return result
