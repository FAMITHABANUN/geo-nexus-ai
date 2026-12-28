from sqlalchemy.orm import Session

from backend.auth import database, routes
from backend.auth.models import User, UserRole
from conftest import auth, make_user


def mock_google(monkeypatch, claims):
    monkeypatch.setattr(routes, "GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setattr(
        routes.google_id_token,
        "verify_oauth2_token",
        lambda credential, request, audience: claims
    )


def test_google_login_creates_researcher_and_returns_working_token(client, monkeypatch):
    mock_google(monkeypatch, {
        "email": "New.Google@Example.com",
        "email_verified": True,
        "sub": "google-sub-123",
        "name": "Google New User",
    })

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"

    profile = client.get(
        "/auth/me",
        headers=auth(response.json()["access_token"])
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == "new.google@example.com"
    assert profile.json()["role"].lower() == "researcher"
    assert profile.json()["is_verified"] is True

    with Session(database.engine) as session:
        user = session.query(User).one()
        assert user.full_name == "Google New User"
        assert user.password_hash.startswith("$argon2")


def test_google_login_preserves_existing_account_role(client, monkeypatch):
    user_id = make_user(
        "geologist@example.com",
        role=UserRole.GEOLOGIST
    )
    mock_google(monkeypatch, {
        "email": "GEOLOGIST@example.com",
        "email_verified": True,
        "sub": "google-sub-456",
        "name": "Existing Geologist",
    })

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 200

    with Session(database.engine) as session:
        user = session.get(User, user_id)
        assert user.role == UserRole.GEOLOGIST
        assert session.query(User).count() == 1


def test_google_login_rejects_inactive_account(client, monkeypatch):
    make_user("inactive@example.com", active=False)
    mock_google(monkeypatch, {
        "email": "inactive@example.com",
        "email_verified": True,
        "sub": "google-sub-789",
        "name": "Inactive User",
    })

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 403


def test_google_login_rejects_unverified_google_email(client, monkeypatch):
    mock_google(monkeypatch, {
        "email": "unverified@example.com",
        "email_verified": False,
        "sub": "google-sub-000",
        "name": "Unverified User",
    })

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 401

    with Session(database.engine) as session:
        assert session.query(User).count() == 0


def test_google_login_rejects_invalid_google_token(client, monkeypatch):
    monkeypatch.setattr(routes, "GOOGLE_CLIENT_ID", "test-google-client-id")

    def reject_token(*args, **kwargs):
        raise ValueError("Invalid token")

    monkeypatch.setattr(
        routes.google_id_token,
        "verify_oauth2_token",
        reject_token
    )

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 401


def test_google_login_reports_missing_server_configuration(client, monkeypatch):
    monkeypatch.setattr(routes, "GOOGLE_CLIENT_ID", "")

    response = client.post("/auth/google", json={"credential": "x" * 40})

    assert response.status_code == 503
