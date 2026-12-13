
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Patient

from app.services.patient_care_service import (
    get_patient_appointments,
    get_patient_referrals,
    get_patient_follow_ups,
    get_patient_vital_signs,
    get_patient_health_trends,
    get_patient_allergies,
    get_patient_access_history,
)


def main():

    with SessionLocal() as db:

        patient = db.scalar(
            select(Patient).where(
                Patient.patient_code == "PAT000001"
            )
        )

        if patient is None:
            raise RuntimeError(
                "Demo Patient One was not found."
            )

        services = {
            "Appointments": get_patient_appointments,
            "Referrals": get_patient_referrals,
            "Follow-ups": get_patient_follow_ups,
            "Vital signs": get_patient_vital_signs,
            "Health trends": get_patient_health_trends,
            "Allergies": get_patient_allergies,
            "Access history": get_patient_access_history,
        }

        print("=" * 60)
        print("PATIENT CARE SERVICE VERIFICATION")
        print("=" * 60)

        print("Patient:", patient.patient_code)

        for name, service in services.items():

            result = service(
                db,
                patient.id,
            )

            if isinstance(result, list):

                print(
                    f"{name}: PASS "
                    f"({len(result)} records)"
                )

                for item in result:
                    print(
                        item.model_dump_json(indent=2)
                    )

            else:
                print(f"{name}: PASS")

                print(
                    result.model_dump_json(indent=2)
                )

        print("=" * 60)
        print("ALL SEVEN SERVICES EXECUTED SUCCESSFULLY")
        print("=" * 60)


if __name__ == "__main__":
    main()
