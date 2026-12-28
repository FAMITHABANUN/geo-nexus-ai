
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.auth.config import DATABASE_PATH_OVERRIDE


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]


# SQLite database location
DATABASE_PATH = (
    Path(DATABASE_PATH_OVERRIDE).resolve()
    if DATABASE_PATH_OVERRIDE
    else BASE_DIR / "geo_nexus.db"
)


# Database connection URL
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"


# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "timeout": 5,
    },
    pool_pre_ping=True,
)


# Enable SQLite foreign-key enforcement
@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):

    cursor = dbapi_connection.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


# Create database session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# Base class for database models
class Base(DeclarativeBase):
    pass


# Database session dependency
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
