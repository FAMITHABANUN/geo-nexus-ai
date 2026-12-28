"""Apply the Phase 1 additive database migrations.

Usage (from the project root, with the virtual environment active):

    python migrate_phase1.py             # back up, then migrate
    python migrate_phase1.py --no-backup # migrate without a backup copy

A consistent copy of the database is written next to it as
geo_nexus.db.bak-<UTC timestamp> before any change. The migrations only
add columns, indexes, triggers and missing tables; no data is deleted.
"""

import argparse
import logging
import sqlite3
from datetime import datetime, timezone

from backend.auth.database import DATABASE_PATH, engine
from backend.auth.db_migrations import (
    apply_migrations,
    find_foreign_key_violations,
)


def backup_database() -> str | None:
    """
    Write a consistent, verified copy of the database next to it.

    Never overwrites an existing backup, and raises RuntimeError (so the
    migration does not run) if the copy fails SQLite's integrity check.
    """

    if not DATABASE_PATH.exists():
        return None

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    backup_path = DATABASE_PATH.with_name(
        f"{DATABASE_PATH.name}.bak-{stamp}"
    )

    counter = 1

    while backup_path.exists():
        backup_path = DATABASE_PATH.with_name(
            f"{DATABASE_PATH.name}.bak-{stamp}-{counter}"
        )
        counter += 1

    source = sqlite3.connect(DATABASE_PATH)
    destination = sqlite3.connect(backup_path)

    try:
        # SQLite online backup: consistent even if the app is running.
        source.backup(destination)
        result = destination.execute("PRAGMA integrity_check").fetchone()
    finally:
        destination.close()
        source.close()

    if not result or result[0] != "ok":
        raise RuntimeError(
            f"The backup {backup_path} failed its integrity check; "
            "the migration was NOT applied. Investigate the database."
        )

    return str(backup_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="skip the pre-migration backup copy"
    )
    arguments = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    print(f"Database: {DATABASE_PATH}")

    if not arguments.no_backup:
        backup_path = backup_database()

        if backup_path:
            print(f"Backup written: {backup_path}")
        else:
            print("No existing database file; nothing to back up.")

    actions = apply_migrations(engine)

    if actions:
        print("Changes applied:")
        for action in actions:
            print(f"  - {action}")
    else:
        print("Database is already up to date. No changes made.")

    violations = find_foreign_key_violations(engine)

    if violations:
        print(
            f"WARNING: {len(violations)} foreign-key violation(s) found "
            "in existing data. Nothing was changed; please review them."
        )
    else:
        print("Foreign-key check: no violations.")


if __name__ == "__main__":
    main()
