import hashlib
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.models import PasswordResetToken

from conftest import PASSWORD, auth, login, make_user, token_for


def test_password_reset_completes_and_revokes_existing_sessions(
    client, monkeypatch
):
    user_id = make_user("reset@example.com")
    old_token = token_for(client, "reset@example.com")
    sent_emails = []

    def fake_send_email(email, name, url):
        sent_emails.append(url)
        return True

    monkeypatch.setattr(
        "backend.auth.routes.send_password_reset_email",
        fake_send_email,
    )

    response = client.post(
        "/auth/forgot-password",
        json={"email": "RESET@example.com"},
    )

    assert response.status_code == 200
    assert len(sent_emails) == 1

    raw_token = parse_qs(
        urlparse(sent_emails[0]).query
    )["reset_token"][0]

    expected_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    with Session(database.engine) as session:
        record = session.query(PasswordResetToken).filter_by(
            user_id=user_id
        ).one()
        assert record.token_hash == expected_hash
        assert record.token_hash != raw_token
        assert record.used_at is None

    new_password = "Brand-New-Pass-1"

    reset = client.post(
        "/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": new_password,
        },
    )

    assert reset.status_code == 200

    assert client.get(
        "/auth/me",
        headers=auth(old_token),
    ).status_code == 401

    assert login(
        client, "reset@example.com", new_password
    ).status_code == 200

    reused = client.post(
        "/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "Another-New-Pass-2",
        },
    )

    assert reused.status_code == 400


def test_password_reset_rejects_expired_token(client, monkeypatch):
    user_id = make_user("expired@example.com")
    sent_emails = []

    def fake_send_email(email, name, url):
        sent_emails.append(url)
        return True

    monkeypatch.setattr(
        "backend.auth.routes.send_password_reset_email",
        fake_send_email,
    )

    response = client.post(
        "/auth/forgot-password",
        json={"email": "expired@example.com"},
    )

    assert response.status_code == 200
    assert len(sent_emails) == 1

    raw_token = parse_qs(
        urlparse(sent_emails[0]).query
    )["reset_token"][0]

    with Session(database.engine) as session:
        record = session.query(PasswordResetToken).filter_by(
            user_id=user_id
        ).one()
        record.expires_at = (
            datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(minutes=1)
        )
        session.commit()

    reset = client.post(
        "/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "Brand-New-Pass-1",
        },
    )

    assert reset.status_code == 400


def test_forgot_password_uses_same_response_for_unknown_email(client):
    response = client.post(
        "/auth/forgot-password",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": (
            "If an account exists for that email, "
            "a password reset link will be sent."
        )
    }

def test_forgot_password_enforces_60_second_cooldown(client, monkeypatch):
    make_user("cooldown@example.com")
    sent_emails = []

    def fake_send_email(email, name, url):
        sent_emails.append(url)
        return True

    monkeypatch.setattr(
        "backend.auth.routes.send_password_reset_email",
        fake_send_email,
    )

    first = client.post(
        "/auth/forgot-password",
        json={"email": "cooldown@example.com"},
    )
    second = client.post(
        "/auth/forgot-password",
        json={"email": "cooldown@example.com"},
    )

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert len(sent_emails) == 1


def test_forgot_password_does_not_send_link_to_inactive_account(
    client, monkeypatch
):
    make_user("inactive@example.com", active=False)
    sent_emails = []

    def fake_send_email(email, name, url):
        sent_emails.append(url)
        return True

    monkeypatch.setattr(
        "backend.auth.routes.send_password_reset_email",
        fake_send_email,
    )

    response = client.post(
        "/auth/forgot-password",
        json={"email": "inactive@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "If an account exists for that email, "
        "a password reset link will be sent."
    )
    assert sent_emails == []


def test_reset_password_rejects_invalid_token(client):
    response = client.post(
        "/auth/reset-password",
        json={
            "token": "x" * 40,
            "new_password": "Brand-New-Pass-1",
        },
    )

    assert response.status_code == 400


def test_forgot_password_enforces_five_requests_per_hour(client, monkeypatch):
    from backend.auth import password_reset

    current_time = [datetime.now(timezone.utc).replace(tzinfo=None)]

    def fake_now():
        return current_time[0]

    monkeypatch.setattr(password_reset, "_utc_now", fake_now)

    responses = []

    for attempt in range(6):
        responses.append(client.post(
            "/auth/forgot-password",
            json={"email": "hourly-limit@example.com"},
        ))
        current_time[0] += timedelta(seconds=61)

    assert all(response.status_code == 200 for response in responses)

    with Session(database.engine) as session:
        from backend.auth.models import PasswordResetRequest

        count = session.query(PasswordResetRequest).count()
        assert count == 5


def test_forgot_password_enforces_twenty_requests_per_ip(client):
    from backend.auth.models import PasswordResetRequest

    responses = []

    for attempt in range(21):
        responses.append(client.post(
            "/auth/forgot-password",
            json={"email": f"ip-limit-{attempt}@example.com"},
        ))

    assert all(response.status_code == 200 for response in responses)

    with Session(database.engine) as session:
        count = session.query(PasswordResetRequest).count()
        assert count == 20
