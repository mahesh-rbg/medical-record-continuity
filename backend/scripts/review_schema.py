
import re

import app.models

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    UniqueConstraint,
    inspect,
)
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable, CreateIndex

from app.database.base import Base
from app.database.session import engine


def review_schema() -> None:
    configure_mappers()

    tables = Base.metadata.sorted_tables

    total_columns = 0
    total_primary_keys = 0
    total_foreign_keys = 0
    total_unique_constraints = 0
    total_check_constraints = 0
    total_indexes = 0

    warnings: list[str] = []
    errors: list[str] = []

    print("=" * 80)
    print("MEDICAL RECORD CONTINUITY SYSTEM")
    print("DATABASE SCHEMA REVIEW")
    print("=" * 80)

    for table in tables:
        print()
        print("-" * 80)
        print(f"TABLE: {table.name}")
        print("-" * 80)

        total_columns += len(table.columns)

        primary_key_columns = [
            column.name
            for column in table.primary_key.columns
        ]

        if primary_key_columns:
            total_primary_keys += 1
        else:
            errors.append(
                f"{table.name}: missing primary key"
            )

        print(f"Columns: {len(table.columns)}")
        print(f"Primary key: {primary_key_columns}")

        foreign_keys = sorted(
            (
                constraint
                for constraint in table.constraints
                if isinstance(
                    constraint,
                    ForeignKeyConstraint,
                )
            ),
            key=lambda item: str(item.name),
        )

        unique_constraints = sorted(
            (
                constraint
                for constraint in table.constraints
                if isinstance(
                    constraint,
                    UniqueConstraint,
                )
            ),
            key=lambda item: str(item.name),
        )

        check_constraints = sorted(
            (
                constraint
                for constraint in table.constraints
                if isinstance(
                    constraint,
                    CheckConstraint,
                )
            ),
            key=lambda item: str(item.name),
        )

        total_foreign_keys += len(foreign_keys)
        total_unique_constraints += len(
            unique_constraints
        )
        total_check_constraints += len(
            check_constraints
        )
        total_indexes += len(table.indexes)

        print("\nForeign keys:")

        for constraint in foreign_keys:
            local_columns = [
                element.parent.name
                for element in constraint.elements
            ]

            target_columns = [
                element.target_fullname
                for element in constraint.elements
            ]

            print(
                f"  {constraint.name}: "
                f"{local_columns} -> {target_columns}"
            )

            print(
                f"    ON DELETE: {constraint.ondelete}"
                f" | ON UPDATE: {constraint.onupdate}"
            )

        print("\nUnique constraints:")

        for constraint in unique_constraints:
            columns = [
                column.name
                for column in constraint.columns
            ]

            print(
                f"  {constraint.name}: {columns}"
            )

        print("\nCheck constraints:")

        for constraint in check_constraints:
            expression = " ".join(
                str(constraint.sqltext).split()
            )

            print(
                f"  {constraint.name}: {expression}"
            )

        print("\nIndexes:")

        for index in sorted(
            table.indexes,
            key=lambda item: str(item.name),
        ):
            columns = [
                column.name
                for column in index.columns
            ]

            print(
                f"  {index.name}: {columns}"
                f" | unique={index.unique}"
            )

        # Check MySQL identifier lengths.

        identifiers = [
            table.name,
            *[column.name for column in table.columns],
            *[
                str(constraint.name)
                for constraint in table.constraints
                if constraint.name is not None
            ],
            *[
                str(index.name)
                for index in table.indexes
                if index.name is not None
            ],
        ]

        for identifier in identifiers:
            if len(identifier) > 64:
                warnings.append(
                    f"{table.name}: identifier exceeds "
                    f"64 characters: {identifier}"
                )

        # Detect check constraints referencing columns
        # with explicit foreign-key referential actions.

        for foreign_key in foreign_keys:
            if not (
                foreign_key.ondelete
                or foreign_key.onupdate
            ):
                continue

            for element in foreign_key.elements:
                column_name = element.parent.name

                pattern = (
                    r"\b"
                    + re.escape(column_name)
                    + r"\b"
                )

                for check in check_constraints:
                    expression = str(check.sqltext)

                    if re.search(
                        pattern,
                        expression,
                        flags=re.IGNORECASE,
                    ):
                        warnings.append(
                            f"{table.name}.{column_name}: "
                            f"foreign key "
                            f"{foreign_key.name} "
                            f"with explicit referential "
                            f"action overlaps check "
                            f"constraint {check.name}"
                        )

        # Compile MySQL table and index definitions.

        try:
            CreateTable(table).compile(
                dialect=mysql.dialect()
            )

            for index in table.indexes:
                CreateIndex(index).compile(
                    dialect=mysql.dialect()
                )

            print("\nMySQL DDL compilation: PASSED")

        except Exception as exc:
            errors.append(
                f"{table.name}: {exc}"
            )

            print("\nMySQL DDL compilation: FAILED")

    print()
    print("=" * 80)
    print("SCHEMA SUMMARY")
    print("=" * 80)

    print(f"Total tables: {len(tables)}")
    print(f"Total columns: {total_columns}")
    print(f"Primary keys: {total_primary_keys}")
    print(
        f"Foreign-key constraints: "
        f"{total_foreign_keys}"
    )
    print(
        f"Unique constraints: "
        f"{total_unique_constraints}"
    )
    print(
        f"Check constraints: "
        f"{total_check_constraints}"
    )
    print(f"Explicit indexes: {total_indexes}")
    print(f"Warnings: {len(warnings)}")
    print(f"Errors: {len(errors)}")

    print()
    print("=" * 80)
    print("COMPATIBILITY WARNINGS")
    print("=" * 80)

    if warnings:
        for number, warning in enumerate(
            warnings,
            start=1,
        ):
            print(f"{number}. {warning}")
    else:
        print("No compatibility warnings detected.")

    print()
    print("=" * 80)
    print("SCHEMA ERRORS")
    print("=" * 80)

    if errors:
        for number, error in enumerate(
            errors,
            start=1,
        ):
            print(f"{number}. {error}")
    else:
        print("No schema compilation errors detected.")

    print()
    print("=" * 80)
    print("CURRENT MYSQL DATABASE")
    print("=" * 80)

    try:
        database_inspector = inspect(engine)

        existing_tables = (
            database_inspector.get_table_names()
        )

        print(f"Existing tables: {existing_tables}")
        print(
            f"Existing table count: "
            f"{len(existing_tables)}"
        )

    except Exception as exc:
        print(
            "Database inspection failed: "
            f"{type(exc).__name__}"
        )
        raise SystemExit(1) from exc

    print()
    print("=" * 80)

    if errors:
        print("SCHEMA REVIEW FAILED")
        raise SystemExit(1)

    if warnings:
        print("SCHEMA REVIEW COMPLETED WITH WARNINGS")
    else:
        print("SCHEMA REVIEW PASSED")

    print("=" * 80)


if __name__ == "__main__":
    review_schema()
