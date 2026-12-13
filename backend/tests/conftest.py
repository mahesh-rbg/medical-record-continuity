
import os

# Select the isolated test configuration
# before importing application modules.

os.environ["MRC_ENV_FILE"] = ".env.test"

import pytest

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, configure_mappers

import app.models

from app.core.config import settings
from app.database.base import Base
from app.database.session import engine


# ==========================================
# Test database safety guard
# ==========================================

@pytest.fixture(
    scope="session",
    autouse=True,
)
def verify_database_environment():

    if settings.APP_ENV != "testing":

        pytest.exit(
            "Unsafe environment: testing required.",
            returncode=1,
        )

    if settings.DB_NAME != (
        "medical_record_continuity_test"
    ):

        pytest.exit(
            "Unsafe database configuration.",
            returncode=1,
        )

    if settings.DB_USER != "medical_test":

        pytest.exit(
            "Unsafe database user.",
            returncode=1,
        )

    if settings.DB_HOST not in (
        "localhost",
        "127.0.0.1",
    ):

        pytest.exit(
            "Only local test databases are allowed.",
            returncode=1,
        )

    configure_mappers()

    expected_tables = set(
        Base.metadata.tables.keys()
    )

    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT DATABASE()")
        ).scalar_one()

        assert database_name == (
            "medical_record_continuity_test"
        )

        actual_tables = set(
            inspect(connection).get_table_names()
        )

        missing_tables = (
            expected_tables - actual_tables
        )

        assert not missing_tables, (
            f"Missing tables: {missing_tables}"
        )

        assert connection.execute(
            text(
                "SELECT @@foreign_key_checks"
            )
        ).scalar_one() == 1

        assert connection.execute(
            text(
                "SELECT @@unique_checks"
            )
        ).scalar_one() == 1

        enforced_checks = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM information_schema.TABLE_CONSTRAINTS
                WHERE CONSTRAINT_SCHEMA = DATABASE()
                  AND CONSTRAINT_TYPE = 'CHECK'
                  AND ENFORCED = 'YES'
            """)
        ).scalar_one()

        assert enforced_checks == 71

        for table in Base.metadata.sorted_tables:

            count = connection.execute(
                text(
                    f"SELECT COUNT(*) FROM `{table.name}`"
                )
            ).scalar_one()

            assert count == 0, (
                f"Test table is not empty: "
                f"{table.name}"
            )

    yield

    # Verify that tests did not leave persistent data.

    with engine.connect() as connection:

        for table in Base.metadata.sorted_tables:

            count = connection.execute(
                text(
                    f"SELECT COUNT(*) FROM `{table.name}`"
                )
            ).scalar_one()

            assert count == 0, (
                f"Test data leaked into table: "
                f"{table.name}"
            )

    engine.dispose()


# ==========================================
# Transaction-isolated database session
# ==========================================

@pytest.fixture
def db_session(
    verify_database_environment,
):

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
