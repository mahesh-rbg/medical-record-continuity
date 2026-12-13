
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database.session import engine

from app.routers.patient_auth import (
    router as patient_auth_router,
)

from app.routers.doctor_auth import (
    router as doctor_auth_router,
)

from app.routers.session_auth import (
    router as session_auth_router,
)


from app.routers.patient_access import (
    router as patient_access_router,
)

from app.routers.revocation import router as revocation_router

from app.routers.patient import router as patient_router

from app.routers.patient_clinical import (
    router as patient_clinical_router,
)

from app.routers.patient_care import (
    router as patient_care_router,
)

from app.routers.doctor import router as doctor_router

from app.routers.patient_registration import (
    router as patient_registration_router,
)

from app.routers.patient_workspace import (
    router as patient_workspace_router,
)

from app.routers.clinical_visit import (
    router as clinical_visit_router,
)

from app.routers.clinical_vital import (
    router as clinical_vital_router,
)

from app.routers.clinical_record import (
    router as clinical_record_router,
)

from app.routers.clinical_prescription import (
    router as clinical_prescription_router,
)

from app.routers.clinical_lab import (
    router as clinical_lab_router,
)

from app.routers.clinical_finalization import (
    router as clinical_finalization_router,
)

from app.routers.clinical_appointments import router as clinical_appointments_router
from app.routers.clinical_care import (
    router as clinical_care_router,
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Patient Referral, Medical Records "
        "and Healthcare Continuity Management API"
    ),
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patient_auth_router)
app.include_router(doctor_auth_router)
app.include_router(session_auth_router)
app.include_router(patient_access_router)
app.include_router(revocation_router)
app.include_router(patient_router)
app.include_router(patient_clinical_router)
app.include_router(patient_care_router)
app.include_router(doctor_router)
app.include_router(patient_registration_router)
app.include_router(patient_workspace_router)
app.include_router(clinical_visit_router)
app.include_router(clinical_vital_router)
app.include_router(clinical_record_router)
app.include_router(clinical_prescription_router)
app.include_router(clinical_lab_router)
app.include_router(clinical_finalization_router)
app.include_router(clinical_care_router)
app.include_router(clinical_appointments_router)

@app.get("/")
def root():
    return {
        "message": f"{settings.APP_NAME} API",
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "medical-record-continuity-backend",
    }


@app.get("/api/health/database")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except SQLAlchemyError:
        logger.error("Database health check failed")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected",
            },
        )
