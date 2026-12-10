from collections.abc import Generator

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, configure_mappers

import app.models
from app.database.base import Base
from app.database.session import engine


@pytest.fixture(scope="session", autouse=True)
def verify_database_environment() -> None:
    """Verify that database tests can run safely."""

    configure_mappers()

    expected_tables = set(Base.metadata.tables.keys())

    with engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()

        if database_name != "medical_record_continuity":
            pytest.fail(
                f"Unexpected database: {database_name}"
            )

        actual_tables = set(
            inspect(connection).get_table_names()
        )

        missing_tables = expected_tables - actual_tables

        if missing_tables:
            pytest.fail(
                f"Missing database tables: {sorted(missing_tables)}"
            )

        foreign_key_checks = connection.execute(
            text("SELECT @@foreign_key_checks")
        ).scalar_one()

        if foreign_key_checks != 1:
            pytest.fail("Foreign-key checks are disabled.")

        unique_checks = connection.execute(
            text("SELECT @@unique_checks")
        ).scalar_one()

        if unique_checks != 1:
            pytest.fail("Unique checks are disabled.")

        enforced_checks = connection.execute(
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

        if enforced_checks != 71:
            pytest.fail(
                f"Expected 71 enforced CHECK constraints, "
                f"found {enforced_checks}."
            )

        for table in Base.metadata.sorted_tables:
            row_count = connection.execute(
                text(f"SELECT COUNT(*) FROM `{table.name}`")
            ).scalar_one()

            if row_count != 0:
                pytest.fail(
                    f"Database is not empty: {table.name}"
                )


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated database session for each test."""

    connection = engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session

    finally:
        try:
            session.close()
        finally:
            try:
                if transaction.is_active:
                    transaction.rollback()
            finally:
                connection.close()