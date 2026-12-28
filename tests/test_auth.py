"""1-2: login, token handling, registration input, token revocation."""

import hashlib
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import jwt
from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.config import ALGORITHM, SECRET_KEY
from backend.auth.models import User, UserRole, PasswordResetToken

from conftest import PASSWORD, auth, login, make_user, token_for


def test_successful_login_returns_working_token(client):
    make_user("geo@example.com")

    response = login(client, "geo@example.com")

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"

    me = client.get("/auth/me", headers=auth(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "geo@example.com"
    assert "password_hash" not in me.json()


def test_login_is_case_insensitive_and_trims(client):
    make_user("geo@example.com")
    assert login(client, "  GEO@Example.COM ").status_code == 200


def test_invalid_login_is_uniform_for_unknown_and_known_accounts(client):
    make_user("geo@example.com")

    wrong_password = login(client, "geo@example.com", "wrong-password-1")
    unknown_user = login(client, "nobody@example.com", "wrong-password-1")

    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_oversized_login_input_is_rejected_without_hashing(client):
    make_user("geo@example.com")

    response = login(client, "geo@example.com", "x" * 5000)

    assert response.status_code == 401


def test_inactive_account_cannot_log_in(client):
    make_user("off@example.com", active=False)

    assert login(client, "off@example.com").status_code == 403


def test_missing_expired_and_tampered_tokens_are_rejected(client):
    user_id = make_user("geo@example.com")
    now = datetime.now(timezone.utc)

    def forge(**claims):
        payload = {"sub": str(user_id), "tv": 0, "iat": now,
                   "exp": now + timedelta(minutes=5)}
        payload.update(claims)
        payload = {k: v for k, v in payload.items() if v is not None}
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    good = forge()
    assert client.get("/auth/me", headers=auth(good)).status_code == 200

    bad_tokens = {
        "expired": forge(exp=now - timedelta(minutes=1)),
        "no exp": forge(exp=None),
        "no sub": forge(sub=None),
        "no tv": forge(tv=None),
        "bool tv": forge(tv=True),
        "wrong tv": forge(tv=7),
        "non numeric sub": forge(sub="abc"),
        "wrong key": jwt.encode(
            {"sub": str(user_id), "tv": 0, "iat": now,
             "exp": now + timedelta(minutes=5)},
            "k" * 40, algorithm=ALGORITHM),
        "garbage": "not-a-jwt",
        "alg none": jwt.encode(
            {"sub": str(user_id), "tv": 0, "iat": now,
             "exp": now + timedelta(minutes=5)}, None, algorithm="none"),
    }

    for name, token in bad_tokens.items():
        response = client.get("/auth/me", headers=auth(token))
        assert response.status_code == 401, name
        assert response.headers["www-authenticate"] == "Bearer"

    assert client.get("/auth/me").status_code == 401


def test_password_change_revokes_old_tokens_and_returns_new_one(client):
    make_user("geo@example.com")
    old_token = token_for(client, "geo@example.com")

    response = client.post(
        "/auth/change-password",
        headers=auth(old_token),
        json={"current_password": PASSWORD, "new_password": "Brand-New-Pass-1"},
    )
    assert response.status_code == 200
    new_token = response.json()["access_token"]

    assert client.get("/auth/me", headers=auth(old_token)).status_code == 401
    assert client.get("/auth/me", headers=auth(new_token)).status_code == 200

    assert login(client, "geo@example.com", PASSWORD).status_code == 401
    assert login(client, "geo@example.com", "Brand-New-Pass-1").status_code == 200


def test_password_change_validation(client):
    make_user("geo@example.com")
    token = token_for(client, "geo@example.com")

    wrong = client.post("/auth/change-password", headers=auth(token),
                        json={"current_password": "nope-nope-1",
                              "new_password": "Brand-New-Pass-1"})
    same = client.post("/auth/change-password", headers=auth(token),
                       json={"current_password": PASSWORD,
                             "new_password": PASSWORD})
    short = client.post("/auth/change-password", headers=auth(token),
                        json={"current_password": PASSWORD,
                              "new_password": "short"})

    assert (wrong.status_code, same.status_code, short.status_code) == (400, 400, 422)


def test_deactivation_revokes_token_even_after_reactivation(client):
    make_user("boss@example.com", role=UserRole.ADMINISTRATOR)
    user_id = make_user("worker@example.com")
    admin_token = token_for(client, "boss@example.com")
    worker_token = token_for(client, "worker@example.com")

    off = client.patch(f"/auth/users/{user_id}/status",
                       headers=auth(admin_token), json={"is_active": False})
    assert off.status_code == 200
    assert client.get("/auth/me", headers=auth(worker_token)).status_code == 401

    on = client.patch(f"/auth/users/{user_id}/status",
                      headers=auth(admin_token), json={"is_active": True})
    assert on.status_code == 200
    # The pre-deactivation token must stay dead.
    assert client.get("/auth/me", headers=auth(worker_token)).status_code == 401
    assert login(client, "worker@example.com").status_code == 200


def test_registration_creates_researcher_and_ignores_role_field(client):
    response = client.post("/auth/register", json={
        "full_name": "New  Person", "email": "New@Example.com",
        "password": "Sup3r-secret!", "role": "administrator",
        "is_active": False, "is_verified": True, "token_version": 99,
    })

    assert response.status_code == 201
    body = response.json()
    assert body["role"].lower() == "researcher"
    assert body["email"] == "new@example.com"
    assert body["full_name"] == "New Person"
    assert body["is_verified"] is False
    assert body["is_active"] is True

    with Session(database.engine) as session:
        user = session.query(User).one()
        assert user.token_version == 0
        assert user.password_hash.startswith("$argon2")


def test_validation_errors_do_not_echo_submitted_secrets(client):
    response = client.post("/auth/register", json={
        "full_name": "A", "email": "not-an-email", "password": "short-pw",
    })

    assert response.status_code == 422
    assert "short-pw" not in response.text
    assert "input" not in response.text
    assert all({"loc", "msg", "type"} == set(e) for e in response.json()["detail"])


def test_registration_rejects_blank_password_and_password_equal_email(client):
    blank = client.post("/auth/register", json={
        "full_name": "Blank Pass", "email": "b@example.com", "password": "        "})
    same = client.post("/auth/register", json={
        "full_name": "Same Pass", "email": "samepass@example.com",
        "password": "samepass@example.com"})

    assert blank.status_code == 422
    assert same.status_code == 422


def test_outdated_password_hash_is_upgraded_on_login(client):
    from argon2 import PasswordHasher
    weak = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(PASSWORD)
    user_id = make_user("old@example.com", password_hash=weak)

    assert login(client, "old@example.com").status_code == 200

    with Session(database.engine) as session:
        upgraded = session.get(User, user_id).password_hash
    assert upgraded != weak and upgraded.startswith("$argon2")
    assert login(client, "old@example.com").status_code == 200


def test_unreadable_stored_hash_is_a_failed_login_not_a_server_error(client):
    make_user("broken@example.com", password_hash="not-a-real-hash")

    assert login(client, "broken@example.com").status_code == 401
