"""Additive, idempotent schema migrations for GEO NEXUS AI.

Migrations create missing tables and add missing columns without dropping
or rewriting existing data. SQLite retains its database triggers; PostgreSQL
uses portable catalog inspection and application-level administrator guards.
"""

from __future__ import annotations

import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError

from backend.auth.database import Base
from backend.auth import models  # noqa: F401 (registers Phase 1 ORM tables)
from backend.auth.login_throttle import THROTTLE_METADATA
from backend.models import DocumentPage, ExtractedFact  # noqa: F401 (Phase 2 ORM tables)


logger = logging.getLogger("geo_nexus.migrations")


ACTIVE_ADMIN_OTHER_THAN_OLD = (
    "(SELECT COUNT(*) FROM users "
    "WHERE UPPER(role) = 'ADMINISTRATOR' AND is_active = 1 "
    "AND id <> OLD.id) = 0"
)

TRIGGERS = {
    "trg_users_keep_active_admin_update": f"""
        CREATE TRIGGER IF NOT EXISTS trg_users_keep_active_admin_update
        BEFORE UPDATE OF role, is_active ON users
        FOR EACH ROW
        WHEN UPPER(OLD.role) = 'ADMINISTRATOR'
             AND OLD.is_active = 1
             AND (UPPER(NEW.role) <> 'ADMINISTRATOR' OR NEW.is_active = 0)
             AND {ACTIVE_ADMIN_OTHER_THAN_OLD}
        BEGIN
            SELECT RAISE(ABORT, 'last_active_administrator');
        END
    """,
    "trg_users_keep_active_admin_delete": f"""
        CREATE TRIGGER IF NOT EXISTS trg_users_keep_active_admin_delete
        BEFORE DELETE ON users
        FOR EACH ROW
        WHEN UPPER(OLD.role) = 'ADMINISTRATOR'
             AND OLD.is_active = 1
             AND {ACTIVE_ADMIN_OTHER_THAN_OLD}
        BEGIN
            SELECT RAISE(ABORT, 'last_active_administrator');
        END
    """,
}


def _column_names(engine: Engine, table: str) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns(table)}


def _add_column_if_missing(
    engine: Engine,
    table: str,
    column: str,
    ddl: str,
    actions: list[str],
) -> None:
    if column in _column_names(engine, table):
        return

    # PostgreSQL supports IF NOT EXISTS. SQLite does not, so its pre-check
    # and duplicate-column recovery remain in place.
    if engine.dialect.name == "postgresql":
        statement = f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {ddl}"
    else:
        statement = f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"

    try:
        with engine.begin() as connection:
            connection.execute(text(statement))
    except (OperationalError, ProgrammingError) as error:
        message = str(error).lower()
        if "duplicate column" not in message and "already exists" not in message:
            raise
        return

    actions.append(f"added column {table}.{column}")


def _index_exists(engine: Engine, name: str) -> bool:
    """Check index existence without relying on expression-index reflection."""

    with engine.connect() as connection:
        if engine.dialect.name == "sqlite":
            result = connection.execute(
                text("""
                    SELECT 1
                    FROM sqlite_master
                    WHERE type = 'index' AND name = :name
                    LIMIT 1
                """),
                {"name": name},
            ).first()
            return result is not None

        if engine.dialect.name == "postgresql":
            result = connection.execute(
                text("""
                    SELECT 1
                    FROM pg_indexes
                    WHERE schemaname = current_schema()
                      AND indexname = :name
                    LIMIT 1
                """),
                {"name": name},
            ).first()
            return result is not None

    inspector = inspect(engine)
    for table in inspector.get_table_names():
        if any(
            index.get("name") == name
            for index in inspector.get_indexes(table)
        ):
            return True

    return False

def _create_unique_index(
    engine: Engine,
    name: str,
    create_sql: str,
    duplicate_sql: str,
    description: str,
    actions: list[str],
) -> None:
    if _index_exists(engine, name):
        return

    with engine.connect() as connection:
        duplicates = connection.execute(text(duplicate_sql)).fetchall()

    if duplicates:
        message = (
            f"SKIPPED unique index {name}: {len(duplicates)} duplicate "
            f"{description} value(s) already exist. Resolve them "
            f"manually, then re-run the migration."
        )
        logger.error(message)
        actions.append(message)
        return

    try:
        with engine.begin() as connection:
            connection.execute(text(create_sql))
    except (IntegrityError, OperationalError, ProgrammingError) as error:
        # Do not delete or rewrite duplicate records. A concurrent migration
        # may also have created the same index after our initial inspection.
        if _index_exists(engine, name):
            return
        if isinstance(error, IntegrityError):
            with engine.connect() as connection:
                duplicates = connection.execute(text(duplicate_sql)).fetchall()
            if duplicates:
                message = (
                    f"SKIPPED unique index {name}: duplicate {description} "
                    "values appeared during migration; no rows were changed."
                )
                logger.error(message)
                actions.append(message)
                return
        raise

    actions.append(f"created unique index {name}")


def _create_trigger_if_missing(
    engine: Engine,
    name: str,
    ddl: str,
    actions: list[str],
) -> None:
    with engine.connect() as connection:
        existed = connection.execute(
            text(
                "SELECT 1 FROM sqlite_master "
                "WHERE type = 'trigger' AND name = :name"
            ),
            {"name": name},
        ).first() is not None

    if existed:
        return

    with engine.begin() as connection:
        connection.execute(text(ddl))

    actions.append(f"created trigger {name}")


def apply_migrations(engine: Engine) -> list[str]:
    """Apply pending migrations and return a list of changes."""

    actions: list[str] = []
    existing_tables = set(inspect(engine).get_table_names())

    # Creates only missing ORM tables; existing rows and tables are retained.
    Base.metadata.create_all(bind=engine, checkfirst=True)
    THROTTLE_METADATA.create_all(bind=engine, checkfirst=True)

    for table in (
        "users",
        "analysis_records",
        "login_throttles",
        "extracted_facts",
        "document_pages",
        "password_reset_tokens",
        "password_reset_requests",
    ):
        if table not in existing_tables:
            actions.append(f"created table {table}")

    _add_column_if_missing(
        engine, "analysis_records", "ai_analysis", "JSON", actions
    )
    _add_column_if_missing(
        engine, "users", "token_version", "INTEGER NOT NULL DEFAULT 0", actions
    )
    _add_column_if_missing(
        engine,
        "login_throttles",
        "pending_attempts",
        "INTEGER NOT NULL DEFAULT 0",
        actions,
    )

    _create_unique_index(
        engine,
        "ux_users_email_lower",
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email_lower "
        "ON users (lower(email))",
        "SELECT lower(email) FROM users "
        "GROUP BY lower(email) HAVING COUNT(*) > 1",
        "email",
        actions,
    )
    _create_unique_index(
        engine,
        "ux_analysis_records_report_id",
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_analysis_records_report_id "
        "ON analysis_records (report_id)",
        "SELECT report_id FROM analysis_records "
        "GROUP BY report_id HAVING COUNT(*) > 1",
        "report_id",
        actions,
    )

    # SQLite trigger syntax is not portable. PostgreSQL's last-admin rule
    # must be enforced by the serialized application transaction layer.
    if engine.dialect.name == "sqlite":
        for name, ddl in TRIGGERS.items():
            _create_trigger_if_missing(engine, name, ddl, actions)

    return actions


def find_foreign_key_violations(engine: Engine) -> list[tuple]:
    """Report existing FK violations where supported; never repair data."""

    if engine.dialect.name == "sqlite":
        with engine.connect() as connection:
            return connection.execute(
                text("PRAGMA foreign_key_check")
            ).fetchall()

    # PostgreSQL enforces declared foreign keys on writes. Check the known
    # application relationships as a defensive audit of pre-existing rows.
    if engine.dialect.name == "postgresql":
        checks = (
            ("analysis_records", "user_id", "users", "id"),
            ("document_pages", "analysis_id", "analysis_records", "id"),
            ("extracted_facts", "analysis_id", "analysis_records", "id"),
            ("password_reset_tokens", "user_id", "users", "id"),
        )
        violations: list[tuple] = []
        inspector = inspect(engine)
        existing = set(inspector.get_table_names())
        with engine.connect() as connection:
            for child, child_key, parent, parent_key in checks:
                if child not in existing or parent not in existing:
                    continue
                rows = connection.execute(text(
                    f"SELECT '{child}', child.id, child.{child_key} "
                    f"FROM {child} AS child "
                    f"LEFT JOIN {parent} AS parent "
                    f"ON child.{child_key} = parent.{parent_key} "
                    f"WHERE child.{child_key} IS NOT NULL "
                    f"AND parent.{parent_key} IS NULL"
                )).fetchall()
                violations.extend(rows)
        return violations

    return []
