"""14-15 + migration safety: foreign keys, unique constraints, and
non-destructive upgrade of an existing (legacy) database."""

import sqlite3
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.db_migrations import (
    apply_migrations,
    find_foreign_key_violations,
)
from backend.auth.models import AnalysisRecord, User, UserRole

from conftest import make_user


def record(user_id, report_id, filename="a.pdf"):
    return AnalysisRecord(
        user_id=user_id, filename=filename, report_id=report_id,
        geological_information={}, validation_status="Passed",
        validation_issues=[], created_at=datetime.now(timezone.utc))


def test_foreign_keys_are_enforced_on_every_connection():
    for _ in range(3):
        with database.engine.connect() as connection:
            assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_record_for_missing_user_is_rejected():
    with Session(database.engine) as session:
        session.add(record(user_id=424242, report_id="a" * 32))
        with pytest.raises(IntegrityError) as error:
            session.commit()
        assert "FOREIGN KEY" in str(error.value.orig).upper()


def test_deleting_a_user_cascades_to_their_records_only():
    keep = make_user("keep@example.com")
    drop = make_user("drop@example.com")

    with Session(database.engine) as session:
        session.add_all([record(keep, "a" * 32), record(drop, "b" * 32)])
        session.commit()

    with database.engine.begin() as connection:
        connection.execute(text("DELETE FROM users WHERE id=:i"), {"i": drop})

    with Session(database.engine) as session:
        assert [r.report_id for r in session.query(AnalysisRecord)] == ["a" * 32]
    assert find_foreign_key_violations(database.engine) == []


def test_duplicate_report_id_is_rejected_by_the_database():
    user_id = make_user("geo@example.com")

    with Session(database.engine) as session:
        session.add(record(user_id, "c" * 32))
        session.commit()

    with Session(database.engine) as session:
        # All required fields are present, so only uniqueness can fail.
        session.add(record(user_id, "c" * 32, filename="other.pdf"))
        with pytest.raises(IntegrityError) as error:
            session.commit()
        assert "UNIQUE" in str(error.value.orig).upper()


def test_email_uniqueness_is_case_insensitive_at_database_level():
    with Session(database.engine) as session:
        session.add(User(full_name="One", email="Mixed@Example.com",
                         password_hash="h", role=UserRole.RESEARCHER))
        session.commit()

    with Session(database.engine) as session:
        session.add(User(full_name="Two", email="mixed@example.com",
                         password_hash="h", role=UserRole.RESEARCHER))
        with pytest.raises(IntegrityError):
            session.commit()


# ------------------------------------------------------------ migrations

LEGACY_SCHEMA = """
CREATE TABLE users (
    id INTEGER NOT NULL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    is_active BOOLEAN NOT NULL,
    is_verified BOOLEAN NOT NULL,
    created_at DATETIME NOT NULL
);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_id ON users (id);
CREATE TABLE analysis_records (
    id INTEGER NOT NULL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    report_id VARCHAR(32) NOT NULL,
    geological_information JSON NOT NULL,
    validation_status VARCHAR(50) NOT NULL,
    validation_issues JSON NOT NULL,
    created_at DATETIME NOT NULL
);
CREATE INDEX ix_analysis_records_user_id ON analysis_records (user_id);
"""


def legacy_engine(tmp_path, extra_sql=""):
    path = tmp_path / "legacy.db"
    connection = sqlite3.connect(path)
    connection.executescript(LEGACY_SCHEMA)
    connection.execute(
        "INSERT INTO users VALUES (1,'Admin One','admin@x.com','HASH1',"
        "'ADMINISTRATOR',1,1,'2026-01-01 00:00:00')")
    connection.execute(
        "INSERT INTO users VALUES (2,'Geo Two','geo@x.com','HASH2',"
        "'GEOLOGIST',1,0,'2026-01-02 00:00:00')")
    connection.execute(
        "INSERT INTO analysis_records VALUES (1,2,'s.pdf','" + "a" * 32 +
        "','{\"location\": \"Karur\"}','Passed','[]','2026-02-01 00:00:00')")
    connection.executescript(extra_sql)
    connection.commit()
    connection.close()
    return create_engine(f"sqlite:///{path.as_posix()}")


def snapshot(engine):
    with engine.connect() as connection:
        return (
            connection.execute(text(
                "SELECT id, full_name, email, password_hash, role, is_active "
                "FROM users ORDER BY id")).fetchall(),
            connection.execute(text(
                "SELECT id, user_id, filename, report_id, geological_information "
                "FROM analysis_records ORDER BY id")).fetchall(),
        )


def test_migration_upgrades_legacy_database_without_losing_data(tmp_path):
    engine = legacy_engine(tmp_path)
    before = snapshot(engine)

    actions = apply_migrations(engine)

    assert snapshot(engine) == before
    joined = " | ".join(actions)
    for expected in ("users.token_version", "analysis_records.ai_analysis",
                     "ux_users_email_lower", "ux_analysis_records_report_id",
                     "trg_users_keep_active_admin_update",
                     "trg_users_keep_active_admin_delete",
                     "table login_throttles"):
        assert expected in joined, expected

    with engine.connect() as connection:
        versions = connection.execute(
            text("SELECT token_version FROM users")).fetchall()
    assert versions == [(0,), (0,)]


def test_migration_is_idempotent(tmp_path):
    engine = legacy_engine(tmp_path)
    apply_migrations(engine)
    before = snapshot(engine)

    assert apply_migrations(engine) == []
    assert snapshot(engine) == before


def test_migration_never_deletes_duplicates_it_cannot_index(tmp_path):
    engine = legacy_engine(
        tmp_path,
        "INSERT INTO users VALUES (3,'Dup','ADMIN@x.com','HASH3','RESEARCHER',"
        "1,0,'2026-01-03 00:00:00');"
        "INSERT INTO analysis_records VALUES (2,2,'t.pdf','" + "a" * 32 +
        "','{}','Passed','[]','2026-02-02 00:00:00');")
    before = snapshot(engine)

    actions = apply_migrations(engine)

    assert snapshot(engine) == before  # nothing removed or rewritten
    skipped = [a for a in actions if a.startswith("SKIPPED")]
    assert len(skipped) == 2
    assert apply_migrations(engine)  # still reports, still does not crash


def test_migration_reports_but_does_not_repair_foreign_key_violations(tmp_path):
    engine = legacy_engine(
        tmp_path,
        "PRAGMA foreign_keys=OFF;"
        "INSERT INTO analysis_records VALUES (9,999,'orphan.pdf','" + "f" * 32 +
        "','{}','Passed','[]','2026-02-03 00:00:00');")

    apply_migrations(engine)

    assert len(find_foreign_key_violations(engine)) == 1
    assert len(snapshot(engine)[1]) == 2


def test_migrated_legacy_database_keeps_last_admin_guard(tmp_path):
    engine = legacy_engine(tmp_path)
    apply_migrations(engine)

    with pytest.raises(IntegrityError) as error:
        with engine.begin() as connection:
            connection.execute(text("UPDATE users SET is_active=0 WHERE id=1"))
    assert "last_active_administrator" in str(error.value.orig)


# ------------------------------- login_throttles upgrade + backup safety

PRE_PENDING_THROTTLE_TABLE = """
CREATE TABLE login_throttles (
    id INTEGER PRIMARY KEY,
    scope VARCHAR(16) NOT NULL,
    key_digest VARCHAR(64) NOT NULL,
    failed_attempts INTEGER NOT NULL,
    window_started_at DATETIME NOT NULL,
    locked_until DATETIME,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT ck_login_throttles_scope CHECK (scope IN ('account', 'ip')),
    CONSTRAINT uq_login_throttles_scope_key_digest UNIQUE (scope, key_digest)
);
CREATE INDEX ix_login_throttles_locked_until ON login_throttles (locked_until);
INSERT INTO login_throttles VALUES
    (1, 'account', '""" + "a" * 64 + """', 3, '2026-03-01 10:00:00',
     NULL, '2026-03-01 10:00:00', '2026-03-01 10:00:00');
INSERT INTO login_throttles VALUES
    (2, 'ip', '""" + "b" * 64 + """', 7, '2026-03-01 10:00:00',
     '2026-03-01 10:15:00', '2026-03-01 10:00:00', '2026-03-01 10:00:00');
"""


def throttle_rows(engine):
    with engine.connect() as connection:
        return connection.execute(text(
            "SELECT id, scope, key_digest, failed_attempts, window_started_at, "
            "locked_until FROM login_throttles ORDER BY id")).fetchall()


def test_migration_adds_pending_column_to_an_existing_throttle_table(tmp_path):
    engine = legacy_engine(tmp_path, PRE_PENDING_THROTTLE_TABLE)
    before_rows = throttle_rows(engine)
    before_users = snapshot(engine)

    actions = apply_migrations(engine)

    assert "added column login_throttles.pending_attempts" in actions
    assert throttle_rows(engine) == before_rows         # data untouched
    assert snapshot(engine) == before_users

    with engine.connect() as connection:
        pending = connection.execute(text(
            "SELECT pending_attempts FROM login_throttles ORDER BY id"
        )).fetchall()
        indexes = {row[1] for row in connection.execute(
            text("PRAGMA index_list(login_throttles)"))}

    assert pending == [(0,), (0,)]
    assert "ix_login_throttles_locked_until" in indexes
    assert apply_migrations(engine) == []               # repeatable


def test_migration_never_drops_existing_tables_columns_or_indexes(tmp_path):
    engine = legacy_engine(tmp_path, PRE_PENDING_THROTTLE_TABLE)

    def schema():
        with engine.connect() as connection:
            tables = {row[0] for row in connection.execute(text(
                "SELECT name FROM sqlite_master WHERE type='table'"))}
            columns = {
                (table, row[1])
                for table in tables
                for row in connection.execute(
                    text(f"PRAGMA table_info({table})"))
            }
            indexes = {row[0] for row in connection.execute(text(
                "SELECT name FROM sqlite_master WHERE type='index' "
                "AND name NOT LIKE 'sqlite_autoindex%'"))}
        return tables, columns, indexes

    tables_before, columns_before, indexes_before = schema()

    apply_migrations(engine)

    tables_after, columns_after, indexes_after = schema()
    assert tables_before <= tables_after
    assert columns_before <= columns_after
    assert indexes_before <= indexes_after


def test_standalone_throttle_script_is_idempotent_and_keeps_rows(tmp_path):
    from sqlalchemy import create_engine
    import add_login_throttle_table as script

    engine = legacy_engine(tmp_path, PRE_PENDING_THROTTLE_TABLE)
    rows_before = throttle_rows(engine)

    original = script.engine
    script.engine = engine
    try:
        script.create_login_throttle_table()
        script.create_login_throttle_table()
    finally:
        script.engine = original

    assert throttle_rows(engine) == rows_before
    with engine.connect() as connection:
        columns = {row[1] for row in connection.execute(
            text("PRAGMA table_info(login_throttles)"))}
    assert "pending_attempts" in columns


def test_backup_is_consistent_verified_and_never_overwritten(
        tmp_path, monkeypatch):
    import migrate_phase1

    source = tmp_path / "geo_nexus.db"
    connection = sqlite3.connect(source)
    connection.executescript(LEGACY_SCHEMA)
    connection.execute(
        "INSERT INTO users VALUES (1,'Admin One','admin@x.com','HASH1',"
        "'ADMINISTRATOR',1,1,'2026-01-01 00:00:00')")
    connection.commit()
    connection.close()
    original_bytes_rows = sqlite3.connect(source).execute(
        "SELECT * FROM users").fetchall()

    monkeypatch.setattr(migrate_phase1, "DATABASE_PATH", source)

    first = migrate_phase1.backup_database()
    second = migrate_phase1.backup_database()

    assert first != second                      # a second run never overwrites
    for backup in (first, second):
        copy = sqlite3.connect(backup)
        assert copy.execute("SELECT * FROM users").fetchall() == original_bytes_rows
        assert copy.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        copy.close()

    # The original database is not modified by taking a backup.
    assert sqlite3.connect(source).execute(
        "SELECT * FROM users").fetchall() == original_bytes_rows


def test_backup_of_a_missing_database_is_a_no_op(tmp_path, monkeypatch):
    import migrate_phase1

    monkeypatch.setattr(migrate_phase1, "DATABASE_PATH", tmp_path / "none.db")

    assert migrate_phase1.backup_database() is None
    assert list(tmp_path.iterdir()) == []
