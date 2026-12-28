"""Upload authentication: tokens are validated BEFORE any body is read.

Two layers are exercised:

* the ASGI middleware on its own, with a ``receive`` callable that fails
  the test if anything tries to read the request body; and
* the full application through ``TestClient``.
"""

import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.config import ALGORITHM, SECRET_KEY
from backend.auth.models import User, UserRole
from backend.auth.tokens import create_access_token
from backend.upload_security import (
    MAX_UPLOAD_SIZE,
    UploadLimitMiddleware,
    save_upload_file,
)

from conftest import (
    UPLOAD_DIR, make_pdf, make_user, pdf_files, token_for,
)

ENDPOINTS = ["/upload-document", "/extract-text", "/analyze-document"]


# ---------------------------------------------------------------- helpers

def make_token(user_id, token_version=0, expires_in=timedelta(minutes=5),
               key=SECRET_KEY, algorithm=ALGORITHM, include=("exp", "iat")):
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "tv": token_version}

    if "iat" in include:
        payload["iat"] = now

    if "exp" in include:
        payload["exp"] = now + expires_in

    return jwt.encode(payload, key, algorithm=algorithm)


def run_middleware(raw_headers, path="/upload-document", method="POST"):
    """
    Drive UploadLimitMiddleware directly.

    Returns (status_code, downstream_called, receive_calls, body).
    """

    state = {"app": False, "receive": 0}
    sent = []

    async def downstream(scope, receive, send):
        state["app"] = True
        await send({"type": "http.response.start", "status": 200,
                    "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def receive():
        state["receive"] += 1
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": [(k.lower().encode(), v.encode()) for k, v in raw_headers],
    }

    asyncio.run(UploadLimitMiddleware(downstream)(scope, receive, send))

    status = next(m["status"] for m in sent
                  if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent
                    if m["type"] == "http.response.body")

    return status, state["app"], state["receive"], body


# ------------------------------------------- middleware: rejected requests

@pytest.fixture()
def worker_id():
    return make_user("geo@example.com", UserRole.GEOLOGIST)


def assert_rejected_without_reading_body(raw_headers, expected=401):
    status, reached_app, receive_calls, _ = run_middleware(raw_headers)

    assert status == expected
    assert reached_app is False
    assert receive_calls == 0, "the request body must never be read"


def test_missing_authorization_header_is_rejected():
    assert_rejected_without_reading_body([])


@pytest.mark.parametrize("value", [
    "",
    "Bearer",
    "Bearer ",
    "Bearer   ",
    "bearer",
    "Basic dXNlcjpwYXNz",
    "Token abc.def.ghi",
    "abc.def.ghi",
    "Bearer a b",
    "Bearer abc\tdef",
    "Bearer not-a-jwt",
    "Bearer a.b.c",
    "Bearer " + "A" * 5000,
])
def test_malformed_authorization_values_are_rejected(value):
    assert_rejected_without_reading_body([("Authorization", value)])


def test_non_ascii_authorization_value_is_rejected():
    scope_headers = [(b"authorization", "Bearer tökén".encode("utf-8"))]
    sent = []

    async def downstream(scope, receive, send):
        raise AssertionError("must not reach the application")

    async def receive():
        raise AssertionError("must not read the body")

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/upload-document",
             "headers": scope_headers}
    asyncio.run(UploadLimitMiddleware(downstream)(scope, receive, send))

    assert sent[0]["status"] == 401


def test_expired_token_is_rejected(worker_id):
    token = make_token(worker_id, expires_in=timedelta(seconds=-30))

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {token}")])


def test_token_with_wrong_signature_is_rejected(worker_id):
    token = make_token(worker_id, key="x" * 40)

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {token}")])


def test_unsigned_alg_none_token_is_rejected(worker_id):
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(worker_id), "tv": 0, "iat": now,
         "exp": now + timedelta(minutes=5)},
        key=None, algorithm="none")

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {token}")])


def test_token_missing_required_claims_is_rejected(worker_id):
    no_exp = make_token(worker_id, include=("iat",))
    no_iat = make_token(worker_id, include=("exp",))

    for token in (no_exp, no_iat):
        assert_rejected_without_reading_body(
            [("Authorization", f"Bearer {token}")])


def test_token_for_unknown_user_is_rejected():
    token = make_token(987654)

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {token}")])


def test_token_for_inactive_user_is_rejected():
    user_id = make_user("off@example.com", UserRole.GEOLOGIST, active=False)
    token = make_token(user_id)

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {token}")])


def test_revoked_token_version_is_rejected(worker_id):
    with Session(database.engine) as session:
        session.get(User, worker_id).token_version = 3
        session.commit()

    stale = make_token(worker_id, token_version=0)

    assert_rejected_without_reading_body(
        [("Authorization", f"Bearer {stale}")])


def test_duplicate_authorization_headers_are_rejected(worker_id):
    good = make_token(worker_id)

    # Which header wins differs between components, so neither may.
    assert_rejected_without_reading_body([
        ("Authorization", "Bearer invalid"),
        ("Authorization", f"Bearer {good}"),
    ])
    assert_rejected_without_reading_body([
        ("Authorization", f"Bearer {good}"),
        ("Authorization", "Bearer invalid"),
    ])
    assert_rejected_without_reading_body([
        ("Authorization", f"Bearer {good}"),
        ("Authorization", f"Bearer {good}"),
    ])


def test_invalid_token_is_rejected_before_the_size_check():
    status, reached_app, receive_calls, _ = run_middleware([
        ("Authorization", "Bearer nonsense"),
        ("Content-Length", str(MAX_UPLOAD_SIZE * 50)),
    ])

    assert status == 401
    assert reached_app is False
    assert receive_calls == 0


def test_unauthenticated_responses_carry_www_authenticate():
    sent = []

    async def downstream(scope, receive, send):
        raise AssertionError("must not reach the application")

    async def receive():
        raise AssertionError("must not read the body")

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/analyze-document",
             "headers": []}
    asyncio.run(UploadLimitMiddleware(downstream)(scope, receive, send))

    headers = dict(sent[0]["headers"])
    assert sent[0]["status"] == 401
    assert headers[b"www-authenticate"] == b"Bearer"


def test_database_failure_during_authentication_fails_closed(
        worker_id, monkeypatch):
    from sqlalchemy.exc import OperationalError

    def broken_session():
        raise OperationalError("SELECT 1", {}, Exception("db down"))

    monkeypatch.setattr(database, "SessionLocal", broken_session)

    token = make_token(worker_id)
    status, reached_app, receive_calls, _ = run_middleware(
        [("Authorization", f"Bearer {token}")])

    assert status == 503
    assert reached_app is False
    assert receive_calls == 0


def test_other_paths_and_methods_are_not_guarded():
    for path, method in (("/reports", "POST"), ("/upload-document", "GET")):
        status, reached_app, _, _ = run_middleware(
            [], path=path, method=method)
        assert (status, reached_app) == (200, True)


# --------------------------------------------------- middleware: valid token

def test_valid_token_reaches_the_application(worker_id):
    token = make_token(worker_id)

    status, reached_app, _, body = run_middleware(
        [("Authorization", f"Bearer {token}")])

    assert (status, reached_app, body) == (200, True, b"ok")


def test_bearer_scheme_is_case_insensitive(worker_id):
    token = make_token(worker_id)

    status, reached_app, _, _ = run_middleware(
        [("Authorization", f"BEARER {token}")])

    assert (status, reached_app) == (200, True)


# ---------------------------------------------------- full application

@pytest.mark.parametrize("path", ENDPOINTS)
def test_invalid_tokens_never_store_a_file(client, worker_id, path):
    expired = make_token(worker_id, expires_in=timedelta(seconds=-5))

    for header in (None, "Bearer", "Bearer garbage", f"Bearer {expired}"):
        headers = {} if header is None else {"Authorization": header}
        response = client.post(
            path, headers=headers,
            files={"file": ("a.pdf", make_pdf(), "application/pdf")})

        assert response.status_code == 401, header
        assert response.headers["www-authenticate"] == "Bearer"
        assert pdf_files(UPLOAD_DIR) == []


@pytest.mark.parametrize("path", ENDPOINTS)
def test_duplicate_authorization_headers_cannot_bypass_the_guard(
        client, worker_id, path):
    good = token_for(client, "geo@example.com")

    response = client.post(
        path,
        headers=[("Authorization", "Bearer invalid"),
                 ("Authorization", f"Bearer {good}")],
        files={"file": ("a.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 401
    assert pdf_files(UPLOAD_DIR) == []


def test_oversized_upload_with_invalid_token_is_401_not_413(client):
    big = b"%PDF-1.4\n" + b"0" * (MAX_UPLOAD_SIZE + 4096)

    response = client.post(
        "/upload-document",
        headers={"Authorization": "Bearer garbage"},
        files={"file": ("big.pdf", big, "application/pdf")})

    assert response.status_code == 401
    assert pdf_files(UPLOAD_DIR) == []


def test_oversized_upload_with_valid_token_is_still_413(client, worker_id):
    token = token_for(client, "geo@example.com")
    big = b"%PDF-1.4\n" + b"0" * (MAX_UPLOAD_SIZE + 4096)

    response = client.post(
        "/upload-document",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("big.pdf", big, "application/pdf")})

    assert response.status_code == 413
    assert pdf_files(UPLOAD_DIR) == []


def test_valid_token_can_still_upload_a_pdf(client, worker_id):
    token = token_for(client, "geo@example.com")

    response = client.post(
        "/upload-document",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("ok.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 200
    assert len(pdf_files(UPLOAD_DIR)) == 1


def test_authenticated_researcher_is_still_forbidden_by_the_endpoint(client):
    make_user("res@example.com", UserRole.RESEARCHER)
    token = token_for(client, "res@example.com")

    response = client.post(
        "/upload-document",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("ok.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 403
    assert pdf_files(UPLOAD_DIR) == []


def test_token_created_by_the_application_is_accepted_by_the_guard(
        client, worker_id):
    token = create_access_token({"sub": str(worker_id), "tv": 0})

    response = client.post(
        "/extract-text",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("ok.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 200


# --------------------------------------------- temporary-file clean-up

class _FakeUpload:
    """Minimal UploadFile stand-in whose read() fails part-way through."""

    def __init__(self, chunks, error):
        self._chunks = list(chunks)
        self._error = error

    async def read(self, size=-1):
        if self._chunks:
            return self._chunks.pop(0)

        raise self._error


@pytest.mark.parametrize("error", [
    asyncio.CancelledError(),          # task cancelled (BaseException)
    ConnectionError("client went away"),
    OSError("disk problem"),
])
def test_partial_file_is_removed_when_the_stream_fails(tmp_path, error):
    destination = tmp_path / "partial.pdf"
    upload = _FakeUpload([b"%PDF-1.4\n" + b"0" * 2048], error)

    async def attempt():
        await save_upload_file(upload, destination)

    with pytest.raises((asyncio.CancelledError, Exception)):
        asyncio.run(attempt())

    assert not destination.exists()


def test_existing_file_is_never_removed_by_a_failed_save(tmp_path):
    destination = tmp_path / "existing.pdf"
    destination.write_bytes(b"someone else's data")

    upload = _FakeUpload([b"%PDF-1.4\n"], ConnectionError("x"))

    async def attempt():
        await save_upload_file(upload, destination)

    with pytest.raises(Exception):
        asyncio.run(attempt())

    assert destination.read_bytes() == b"someone else's data"


# ------------------------------------- role check before the body is read

def test_researcher_is_rejected_with_403_before_the_body_is_read():
    user_id = make_user("res2@example.com", UserRole.RESEARCHER)
    token = make_token(user_id)

    for path in ENDPOINTS:
        status, reached_app, receive_calls, body = run_middleware(
            [("Authorization", f"Bearer {token}")], path=path)

        assert status == 403, path
        assert reached_app is False
        assert receive_calls == 0, "the body must never be read"
        assert b"permission" in body


def test_403_is_checked_before_the_size_limit():
    user_id = make_user("res3@example.com", UserRole.RESEARCHER)
    token = make_token(user_id)

    status, reached_app, receive_calls, _ = run_middleware([
        ("Authorization", f"Bearer {token}"),
        ("Content-Length", str(MAX_UPLOAD_SIZE * 50)),
    ])

    assert (status, reached_app, receive_calls) == (403, False, 0)


@pytest.mark.parametrize("role", [UserRole.ADMINISTRATOR, UserRole.GEOLOGIST])
def test_upload_roles_reach_the_application(role):
    user_id = make_user(f"{role.value}@example.com", role)
    token = make_token(user_id)

    status, reached_app, _, _ = run_middleware(
        [("Authorization", f"Bearer {token}")])

    assert (status, reached_app) == (200, True)


def test_middleware_and_endpoint_use_the_same_role_set():
    from backend.auth.permissions import UPLOAD_ROLES

    assert set(UPLOAD_ROLES) == {UserRole.ADMINISTRATOR, UserRole.GEOLOGIST}


@pytest.mark.parametrize("path", ENDPOINTS)
def test_researcher_gets_403_and_nothing_is_stored(client, path):
    make_user("res4@example.com", UserRole.RESEARCHER)
    token = token_for(client, "res4@example.com")
    big = b"%PDF-1.4\n" + b"0" * (MAX_UPLOAD_SIZE + 4096)

    response = client.post(
        path, headers={"Authorization": f"Bearer {token}"},
        files={"file": ("big.pdf", big, "application/pdf")})

    assert response.status_code == 403   # not 413: role checked first
    assert pdf_files(UPLOAD_DIR) == []


def test_invalid_token_is_still_401_not_403():
    status, _, receive_calls, _ = run_middleware(
        [("Authorization", "Bearer garbage")])

    assert (status, receive_calls) == (401, 0)
