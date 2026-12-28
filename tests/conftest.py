"""Isolated test environment.

Every path the application uses (database, uploads, reports) is pointed
at a throw-away temporary directory BEFORE the backend is imported, and
the suite refuses to run if the database path is not inside it. The real
geo_nexus.db is never opened.
"""

import io
import os
import secrets
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

_TMP = Path(tempfile.mkdtemp(prefix="geo_nexus_tests_"))

os.environ["GEO_NEXUS_DATABASE_PATH"] = str(_TMP / "test.db")
os.environ["GEO_NEXUS_UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["GEO_NEXUS_REPORT_DIR"] = str(_TMP / "reports")
os.environ["GEO_NEXUS_SECRET_KEY"] = secrets.token_hex(32)
os.environ["GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY"] = secrets.token_hex(32)
os.environ["GEO_NEXUS_LOGIN_ACCOUNT_MAX_FAILURES"] = "5"
os.environ["GEO_NEXUS_LOGIN_IP_MAX_FAILURES"] = "20"
os.environ["GEO_NEXUS_LOGIN_WINDOW_MINUTES"] = "15"
os.environ["GEO_NEXUS_LOGIN_LOCKOUT_MINUTES"] = "15"
os.environ.pop("EMAIL_ADDRESS", None)
os.environ.pop("EMAIL_APP_PASSWORD", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from backend.auth import database  # noqa: E402

assert str(database.DATABASE_PATH).startswith(str(_TMP)), (
    "Refusing to run: test database is not isolated."
)

from backend.auth.db_migrations import apply_migrations  # noqa: E402
from backend.auth.models import User, UserRole  # noqa: E402
from backend.auth.security import hash_password  # noqa: E402
from backend import main  # noqa: E402

# Create the schema once, exactly as application start-up does.
apply_migrations(database.engine)

PASSWORD = "Correct-Horse-9"
PASSWORD_HASH = hash_password(PASSWORD)

UPLOAD_DIR = main.UPLOAD_DIR
REPORT_DIR = main.REPORT_DIR

assert str(UPLOAD_DIR).startswith(str(_TMP))
assert str(REPORT_DIR).startswith(str(_TMP))


@pytest.fixture(autouse=True)
def clean_state():
    """Fresh tables, upload and report folders for every test."""

    with database.engine.begin() as connection:
        # The last-administrator triggers (correctly) block deleting the
        # final admin, so they are dropped for cleanup and re-created.
        connection.execute(text(
            "DROP TRIGGER IF EXISTS trg_users_keep_active_admin_delete"
        ))
        connection.execute(text(
            "DROP TRIGGER IF EXISTS trg_users_keep_active_admin_update"
        ))
        connection.execute(text("DELETE FROM analysis_records"))
        connection.execute(text("DELETE FROM login_throttles"))
        connection.execute(text("DELETE FROM password_reset_tokens"))
        connection.execute(text("DELETE FROM password_reset_requests"))
        connection.execute(text("DELETE FROM users"))

    apply_migrations(database.engine)

    for folder in (UPLOAD_DIR, REPORT_DIR):
        for path in folder.glob("*"):
            path.unlink()

    yield


@pytest.fixture()
def client():
    with TestClient(main.app) as test_client:
        yield test_client


@pytest.fixture()
def lenient_client():
    """Returns 500 responses instead of re-raising server exceptions."""

    with TestClient(main.app, raise_server_exceptions=False) as test_client:
        yield test_client


def new_client(ip="203.0.113.10", **kwargs):
    """A client that appears to connect from the given address."""

    return TestClient(main.app, client=(ip, 50000), **kwargs)


def make_user(
    email,
    role=UserRole.RESEARCHER,
    active=True,
    password_hash=PASSWORD_HASH,
    full_name="Test User",
):
    with Session(database.engine) as session:
        user = User(
            full_name=full_name,
            email=email.lower(),
            password_hash=password_hash,
            role=role,
            is_active=active,
            is_verified=True,
        )
        session.add(user)
        session.commit()
        return user.id


def login(test_client, email, password=PASSWORD):
    return test_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )


def token_for(test_client, email, password=PASSWORD):
    response = login(test_client, email, password)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


GEOLOGICAL_TEXT = [
    "Location: Karur, Tamil Nadu",
    "Mineral: Limestone",
    "Survey Date: 2026-03-14",
    "Borehole ID: BH-KR-001",
    "Depth: 125 metres",
    "Rock Type: Sedimentary Rock",
    "Formation: Karur Formation",
    "Latitude: 10.9601",
    "Longitude: 78.0766",
    "Weathering and erosion have influenced the region.",
    "Mineralization is observed in the geological area.",
]


def make_pdf(lines=None, pages=1) -> bytes:
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)

    for _ in range(pages):
        y = 800
        for line in (lines if lines is not None else GEOLOGICAL_TEXT):
            pdf.drawString(60, y, line)
            y -= 18
        pdf.showPage()

    pdf.save()
    return buffer.getvalue()


def make_blank_pdf(pages=1) -> bytes:
    """A PDF with no extractable text (like a scanned document)."""

    from pypdf import PdfWriter

    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def make_encrypted_pdf() -> bytes:
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(io.BytesIO(make_pdf()))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt("owner-secret")

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def pdf_files(folder):
    return sorted(path.name for path in folder.glob("*"))
