"""Error handling consistency and regression of public endpoints."""

from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from backend import main
from backend.auth.models import UserRole

from conftest import auth, make_user, token_for


def test_root_and_health_still_work(client):
    assert client.get("/").json()["status"] == "Backend is running successfully"
    assert client.get("/health").json()["status"] == "Healthy"


def test_unexpected_error_returns_generic_json_without_internals(lenient_client, monkeypatch):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    headers = auth(token_for(lenient_client, "geo@example.com"))

    def boom(*args, **kwargs):
        raise RuntimeError("secret /srv/geo/internal/path password=hunter2")

    monkeypatch.setattr(main, "generate_geological_report", boom)
    from conftest import make_pdf
    response = lenient_client.post(
        "/analyze-document", headers=headers,
        files={"file": ("a.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 500
    assert response.json()["detail"] == "An internal error occurred."
    assert "hunter2" not in response.text and "/srv/" not in response.text
    assert response.headers["x-request-id"] == response.json()["request_id"]


def test_database_errors_map_to_safe_status_codes(lenient_client):
    cases = {
        "integrity": (IntegrityError(
            "INSERT INTO t", {}, Exception("UNIQUE constraint failed: users.email")), 409),
        "locked": (OperationalError(
            "SELECT x FROM t", {}, Exception("database is locked")), 503),
        "generic": (SQLAlchemyError("problem in /var/db/geo.db"), 500),
    }

    for name, (error, _) in cases.items():
        def probe(error=error):
            raise error

        main.app.add_api_route(f"/_probe/{name}", probe, methods=["GET"])

    try:
        for name, (_, expected) in cases.items():
            response = lenient_client.get(f"/_probe/{name}")

            assert response.status_code == expected, (name, response.text)
            assert "request_id" in response.json()

            for leak in ("INSERT", "SELECT", "UNIQUE", "locked",
                         "/var/db", "geo.db", "users.email"):
                assert leak not in response.text, (name, leak)

        assert lenient_client.get("/_probe/locked").headers["retry-after"] == "5"

    finally:
        main.app.router.routes[:] = [
            route for route in main.app.router.routes
            if not getattr(route, "path", "").startswith("/_probe/")
        ]


def test_register_validation_messages_are_clean(client):
    response = client.post("/auth/register", json={})
    assert response.status_code == 422
    assert "input" not in response.text


def test_security_headers_present(client):
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"

    auth_response = client.get("/auth/me")
    assert auth_response.headers["cache-control"] == "no-store"


def test_cors_allows_configured_origin_only(client):
    ok = client.options("/auth/login", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type"})
    bad = client.options("/auth/login", headers={
        "Origin": "http://evil.example",
        "Access-Control-Request-Method": "POST"})

    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_cors_headers_survive_error_responses(lenient_client, monkeypatch):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    headers = auth(token_for(lenient_client, "geo@example.com"))
    headers["Origin"] = "http://localhost:5173"

    def boom(*args, **kwargs):
        raise RuntimeError("x")

    monkeypatch.setattr(main, "generate_geological_report", boom)
    from conftest import make_pdf
    response = lenient_client.post(
        "/analyze-document", headers=headers,
        files={"file": ("a.pdf", make_pdf(), "application/pdf")})

    assert response.status_code == 500
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
