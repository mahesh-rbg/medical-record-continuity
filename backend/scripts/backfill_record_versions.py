
from sqlalchemy import select

from app.database.session import SessionLocal

from app.models import (
    HospitalVisit,
    MedicalRecord,
    RecordVersion,
)

from app.services.record_version_service import (
    create_record_version,
    build_record_snapshot,
    calculate_snapshot_checksum,
)

from app.services.clinical_finalization_service import (
    ensure_current_snapshot,
)

from scripts.seed_clinical_data import (
    verify_environment,
    load_identities,
    VISIT_LOCATIONS,
    code,
)


def backfill(db):

    verify_environment(db)

    patients, doctors, hospitals = load_identities(db)

    created = 0
    existing = 0

    for number in range(1, 16):

        patient_index = (number - 1) // 3
        visit_index = (number - 1) % 3

        doctor_index, hospital_index = (
            VISIT_LOCATIONS[patient_index][visit_index]
        )

        visit = db.scalar(
            select(HospitalVisit)
            .where(
                HospitalVisit.visit_code
                == code("VIS", number)
            )
            .with_for_update()
        )

        if visit is None:
            raise RuntimeError(
                f"Missing seeded visit {number}"
            )

        if (
            visit.patient_id != patients[patient_index].id
            or visit.doctor_id != doctors[doctor_index].id
            or visit.hospital_id != hospitals[hospital_index].id
            or visit.status != "completed"
        ):
            raise RuntimeError(
                f"Unexpected seeded visit {number}"
            )

        record = db.scalar(
            select(MedicalRecord)
            .where(
                MedicalRecord.record_code
                == code("REC", number)
            )
            .with_for_update()
        )

        if record is None:
            raise RuntimeError(
                f"Missing seeded record {number}"
            )

        if (
            record.visit_id != visit.id
            or record.finalized_by_doctor_id != visit.doctor_id
            or record.status not in ("finalized", "amended")
            or record.is_archived
        ):
            raise RuntimeError(
                f"Unexpected record state: {record.record_code}"
            )

        versions = db.scalars(
            select(RecordVersion)
            .where(
                RecordVersion.medical_record_id
                == record.id
            )
            .with_for_update()
        ).all()

        if versions:

            for version in versions:

                if (
                    calculate_snapshot_checksum(
                        version.snapshot_data
                    )
                    != version.snapshot_checksum
                ):
                    raise RuntimeError(
                        f"Invalid checksum: {record.record_code}"
                    )

            ensure_current_snapshot(db, record)

            existing += 1
            continue

        if (
            record.version_number != 1
            or record.status != "finalized"
            or record.clinical_notes
            != (
                "Synthetic clinical record. "
                "Not intended for real medical use."
            )
        ):
            raise RuntimeError(
                f"Cannot safely backfill {record.record_code}"
            )

        before = build_record_snapshot(record)

        create_record_version(
            db,
            record=record,
            doctor_id=record.finalized_by_doctor_id,
            change_type="created",
            change_reason=(
                "Administrative baseline backfill of existing "
                "fictional seed data. Original doctor attribution "
                "preserved. No historical clinical event recreated."
            ),
        )

        db.refresh(record)

        if build_record_snapshot(record) != before:
            raise RuntimeError(
                "Clinical record changed unexpectedly."
            )

        ensure_current_snapshot(db, record)

        created += 1

        print(f"Created baseline: {record.record_code}")

    if created + existing != 15:
        raise RuntimeError("Unexpected record count.")

    return created, existing


def main():

    with SessionLocal() as db:

        try:

            created, existing = backfill(db)

            db.commit()

            print("=" * 50)
            print("RECORD VERSION BACKFILL SUCCESSFUL")
            print(f"New snapshots: {created}")
            print(f"Existing valid snapshots: {existing}")
            print(f"Verified records: {created + existing}")
            print("Clinical records unchanged.")
            print("=" * 50)

        except Exception:

            db.rollback()

            print("Backfill failed. Transaction rolled back.")

            raise


if __name__ == "__main__":
    main()
