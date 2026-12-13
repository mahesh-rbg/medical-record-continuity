from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database.base import Base


def test_database_connection(db_session: Session) -> None:
    result = db_session.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1


def test_database_name(db_session: Session) -> None:
    database_name = db_session.execute(
        text("SELECT DATABASE()")
    ).scalar_one()

    assert database_name == "medical_record_continuity_test"


def test_application_table_count(db_session: Session) -> None:
    inspector = inspect(db_session.connection())

    tables = [
        table
        for table in inspector.get_table_names()
        if table != "alembic_version"
    ]

    assert len(tables) == 20


def test_registered_models() -> None:
    assert len(Base.metadata.tables) == 20
    assert len(list(Base.registry.mappers)) == 20


def test_foreign_key_checks(db_session: Session) -> None:
    result = db_session.execute(
        text("SELECT @@foreign_key_checks")
    ).scalar_one()

    assert result == 1


def test_unique_checks(db_session: Session) -> None:
    result = db_session.execute(
        text("SELECT @@unique_checks")
    ).scalar_one()

    assert result == 1


def test_check_constraints(db_session: Session) -> None:
    result = db_session.execute(
        text(
            """
            SELECT COUNT(*)
            FROM information_schema.TABLE_CONSTRAINTS
            WHERE TABLE_SCHEMA = DATABASE()
              AND CONSTRAINT_TYPE = 'CHECK'
              AND ENFORCED = 'YES'
            """
        )
    ).scalar_one()

    assert result == 71


def test_alembic_revision(db_session: Session) -> None:
    revision = db_session.execute(
        text("SELECT version_num FROM alembic_version")
    ).scalar_one()

    assert revision == "d511a16cfbd4"


def test_application_column_count(db_session: Session) -> None:
    inspector = inspect(db_session.connection())

    tables = [
        table
        for table in inspector.get_table_names()
        if table != "alembic_version"
    ]

    column_count = sum(
        len(inspector.get_columns(table))
        for table in tables
    )

    assert column_count == 324