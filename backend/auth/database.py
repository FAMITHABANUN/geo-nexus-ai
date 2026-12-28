"""Database engine configuration for SQLite development and PostgreSQL deployment."""

import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.auth.config import DATABASE_PATH_OVERRIDE


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]


# Test and explicit local database-path overrides always take precedence.
# This prevents an inherited deployment DATABASE_URL from redirecting the
# isolated test suite to a real Neon database.
DATABASE_PATH = (
    Path(DATABASE_PATH_OVERRIDE).resolve()
    if DATABASE_PATH_OVERRIDE
    else BASE_DIR / "geo_nexus.db"
)

_configured_database_url = os.getenv("DATABASE_URL", "").strip()

if DATABASE_PATH_OVERRIDE:
    DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"
elif _configured_database_url:
    # Normalize standard PostgreSQL URLs to the installed psycopg 3 driver.
    if _configured_database_url.startswith("postgres://"):
        DATABASE_URL = _configured_database_url.replace(
            "postgres://", "postgresql+psycopg://", 1
        )
    elif _configured_database_url.startswith("postgresql://"):
        DATABASE_URL = _configured_database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
    else:
        DATABASE_URL = _configured_database_url
else:
    DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"


# SQLite-specific connection options must not be passed to PostgreSQL.
connect_args = (
    {"check_same_thread": False, "timeout": 5}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)


# SQLite requires foreign-key enforcement to be enabled per connection.
# PostgreSQL enforces declared foreign keys natively.
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
