"""Manual, additive migration for persistent login-throttle state."""

from sqlalchemy import text

from backend.auth.database import engine
from backend.auth.db_migrations import _add_column_if_missing


CREATE_LOGIN_THROTTLES_TABLE = """
CREATE TABLE IF NOT EXISTS login_throttles (
    id INTEGER PRIMARY KEY,
    scope VARCHAR(16) NOT NULL,
    key_digest VARCHAR(64) NOT NULL,
    failed_attempts INTEGER NOT NULL,
    pending_attempts INTEGER NOT NULL DEFAULT 0,
    window_started_at DATETIME NOT NULL,
    locked_until DATETIME,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT ck_login_throttles_scope
        CHECK (scope IN ('account', 'ip')),
    CONSTRAINT uq_login_throttles_scope_key_digest
        UNIQUE (scope, key_digest)
)
"""


CREATE_LOCKED_UNTIL_INDEX = """
CREATE INDEX IF NOT EXISTS ix_login_throttles_locked_until
ON login_throttles (locked_until)
"""


def create_login_throttle_table():
    """Create only the new throttle table and index in one transaction."""

    with engine.begin() as connection:
        connection.execute(text(CREATE_LOGIN_THROTTLES_TABLE))
        connection.execute(text(CREATE_LOCKED_UNTIL_INDEX))

    # Tables created by an earlier build get the new column (no data lost).
    actions: list[str] = []
    _add_column_if_missing(
        engine, "login_throttles", "pending_attempts",
        "INTEGER NOT NULL DEFAULT 0", actions
    )

    for action in actions:
        print(action)

    print("Login throttle table and index are ready.")


if __name__ == "__main__":
    create_login_throttle_table()
