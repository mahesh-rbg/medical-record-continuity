
import hashlib
import json

from datetime import datetime, timezone

from sqlalchemy.orm import Session as DBSession

from app.database.mixins import utc_now

from app.models import (
    MedicalRecord,
    RecordVersion,
)

from app.schemas.clinical_record import (
    CLINICAL_RECORD_FIELDS,
)


def serialize_timestamp(
    value: datetime | None,
) -> str | None:

    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(
            tzinfo=timezone.utc
        )

    return value.astimezone(
        timezone.utc
    ).isoformat()


def build_record_snapshot(
    record: MedicalRecord,
) -> dict:

    snapshot = {
        "record_code": record.record_code,
        "visit_id": record.visit_id,

        "status": record.status,
        "version_number": record.version_number,

        "finalized_at": serialize_timestamp(
            record.finalized_at
        ),

        "finalized_by_doctor_id": (
            record.finalized_by_doctor_id
        ),

        "is_archived": record.is_archived,

        "archived_at": serialize_timestamp(
            record.archived_at
        ),

        "created_at": serialize_timestamp(
            record.created_at
        ),

        "updated_at": serialize_timestamp(
            record.updated_at
        ),
    }

    for field in CLINICAL_RECORD_FIELDS:

        snapshot[field] = getattr(
            record,
            field,
        )

    return snapshot


def calculate_snapshot_checksum(
    snapshot: dict,
) -> str:

    canonical_json = json.dumps(
        snapshot,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )

    return hashlib.sha256(
        canonical_json.encode("utf-8")
    ).hexdigest()


def create_record_version(
    db: DBSession,
    *,
    record: MedicalRecord,
    doctor_id: int,
    change_type: str,
    change_reason: str,
) -> RecordVersion:

    db.flush()

    snapshot = build_record_snapshot(
        record
    )

    version = RecordVersion(
        medical_record_id=record.id,

        version_number=(
            record.version_number
        ),

        changed_by_doctor_id=doctor_id,

        change_type=change_type,
        change_reason=change_reason,

        snapshot_data=snapshot,

        snapshot_checksum=(
            calculate_snapshot_checksum(
                snapshot
            )
        ),

        created_at=utc_now(),
    )

    db.add(version)
    db.flush()

    return version
