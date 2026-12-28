"""8-11: duplicate / concurrent registration, role authorization,
administrator-only routes, ownership of analysis records."""

import threading

import pytest
from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.models import AnalysisRecord, User, UserRole

from conftest import (
    auth, make_pdf, make_user, new_client, token_for,
)


def register(client, email, name="Some Person"):
    return client.post("/auth/register", json={
        "full_name": name, "email": email, "password": "Sup3r-secret!"})


def test_duplicate_email_registration_is_rejected_case_insensitively(client):
    assert register(client, "Dup@Example.com").status_code == 201
    assert register(client, "dup@example.com").status_code == 409
    assert register(client, "DUP@EXAMPLE.COM").status_code == 409

    with Session(database.engine) as session:
        assert session.query(User).count() == 1


def test_concurrent_duplicate_registration_creates_exactly_one_user():
    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(10)

    def attempt(index):
        worker = new_client(f"203.0.113.{index + 1}")
        barrier.wait()
        status = register(worker, "Race@Example.com").status_code
        with lock:
            results.append(status)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(201) == 1, results
    assert results.count(409) == 9, results

    with Session(database.engine) as session:
        assert session.query(User).count() == 1


def test_concurrent_duplicate_differing_only_by_case():
    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(2)

    def attempt(email, ip):
        worker = new_client(ip)
        barrier.wait()
        status = register(worker, email).status_code
        with lock:
            results.append(status)

    threads = [
        threading.Thread(target=attempt, args=("Case@Example.com", "203.0.113.1")),
        threading.Thread(target=attempt, args=("cASE@example.COM", "203.0.113.2")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == [201, 409]


# ---------------------------------------------------------------- RBAC

ADMIN_ROUTES = [
    ("get", "/auth/users", None),
    ("patch", "/auth/users/1/role", {"role": "geologist"}),
    ("patch", "/auth/users/1/status", {"is_active": False}),
]


def call(client, method, path, token=None, json=None):
    headers = auth(token) if token else {}
    return getattr(client, method)(path, headers=headers, json=json) \
        if json is not None else getattr(client, method)(path, headers=headers)


def test_unauthenticated_requests_to_protected_routes_get_401(client):
    protected = [
        ("get", "/auth/me"), ("get", "/auth/users"), ("get", "/reports"),
        ("get", "/analysis/latest"), ("get", "/download-report/" + "a" * 32),
        ("patch", "/auth/me"), ("post", "/auth/change-password"),
    ]
    for method, path in protected:
        response = getattr(client, method)(path)
        assert response.status_code == 401, path

    for path in ("/upload-document", "/extract-text", "/analyze-document"):
        files = {"file": ("a.pdf", make_pdf(), "application/pdf")}
        assert client.post(path, files=files).status_code == 401, path


def test_admin_only_routes_enforced_per_role(client):
    admin_id = make_user("admin@example.com", UserRole.ADMINISTRATOR)
    make_user("geo@example.com", UserRole.GEOLOGIST)
    make_user("res@example.com", UserRole.RESEARCHER)
    tokens = {name: token_for(client, f"{name}@example.com")
              for name in ("admin", "geo", "res")}

    for method, path, body in ADMIN_ROUTES:
        assert call(client, method, path, None, body).status_code == 401
        for name in ("geo", "res"):
            assert call(client, method, path, tokens[name], body).status_code == 403, (
                name, path)

    users = client.get("/auth/users", headers=auth(tokens["admin"]))
    assert users.status_code == 200
    assert {u["email"] for u in users.json()} == {
        "admin@example.com", "geo@example.com", "res@example.com"}
    assert admin_id


def test_admin_can_change_another_users_role_and_it_applies_immediately(client):
    make_user("admin@example.com", UserRole.ADMINISTRATOR)
    target = make_user("res@example.com", UserRole.RESEARCHER)
    admin_token = token_for(client, "admin@example.com")
    res_token = token_for(client, "res@example.com")

    files = {"file": ("a.pdf", make_pdf(), "application/pdf")}
    assert client.post("/upload-document", headers=auth(res_token),
                       files=files).status_code == 403

    promoted = client.patch(f"/auth/users/{target}/role",
                            headers=auth(admin_token), json={"role": "geologist"})
    assert promoted.status_code == 200

    files = {"file": ("a.pdf", make_pdf(), "application/pdf")}
    assert client.post("/upload-document", headers=auth(res_token),
                       files=files).status_code == 200


def test_user_cannot_change_own_role_or_escalate_via_profile(client):
    make_user("res@example.com", UserRole.RESEARCHER)
    token = token_for(client, "res@example.com")
    me = client.get("/auth/me", headers=auth(token)).json()

    assert client.patch(f"/auth/users/{me['id']}/role", headers=auth(token),
                        json={"role": "administrator"}).status_code == 403

    sneaky = client.patch("/auth/me", headers=auth(token), json={
        "full_name": "Renamed User", "role": "administrator",
        "is_active": True, "token_version": 5})
    assert sneaky.status_code == 200
    assert sneaky.json()["full_name"] == "Renamed User"
    assert sneaky.json()["role"].lower() == "researcher"


def test_invalid_role_value_and_missing_user_are_clean_errors(client):
    make_user("admin@example.com", UserRole.ADMINISTRATOR)
    token = token_for(client, "admin@example.com")

    assert client.patch("/auth/users/1/role", headers=auth(token),
                        json={"role": "superuser"}).status_code == 422
    assert client.patch("/auth/users/99999/role", headers=auth(token),
                        json={"role": "geologist"}).status_code == 404
    assert client.patch("/auth/users/99999/status", headers=auth(token),
                        json={"is_active": False}).status_code == 404


def _analyze(client, token, name="survey.pdf"):
    return client.post("/analyze-document", headers=auth(token),
                       files={"file": (name, make_pdf(), "application/pdf")})


def test_users_cannot_access_each_others_records_but_admin_can(client):
    make_user("admin@example.com", UserRole.ADMINISTRATOR)
    make_user("geo1@example.com", UserRole.GEOLOGIST)
    make_user("geo2@example.com", UserRole.GEOLOGIST)
    admin = token_for(client, "admin@example.com")
    geo1 = token_for(client, "geo1@example.com")
    geo2 = token_for(client, "geo2@example.com")

    report = _analyze(client, geo1)
    assert report.status_code == 200, report.text
    report_id = report.json()["report_id"]

    own = client.get("/reports", headers=auth(geo1)).json()
    other = client.get("/reports", headers=auth(geo2)).json()
    assert own["total"] == 1 and other["total"] == 0
    assert client.get("/reports", headers=auth(admin)).json()["total"] == 1

    assert client.get(f"/download-report/{report_id}",
                      headers=auth(geo1)).status_code == 200
    assert client.get(f"/download-report/{report_id}",
                      headers=auth(geo2)).status_code == 403
    assert client.get(f"/download-report/{report_id}",
                      headers=auth(admin)).status_code == 200

    assert client.get("/analysis/latest", headers=auth(geo2)).status_code == 404
    assert client.get("/analysis/latest", headers=auth(geo1)).status_code == 200


def test_researcher_cannot_upload_or_analyze(client):
    make_user("res@example.com", UserRole.RESEARCHER)
    token = token_for(client, "res@example.com")

    for path in ("/upload-document", "/extract-text", "/analyze-document"):
        files = {"file": ("a.pdf", make_pdf(), "application/pdf")}
        assert client.post(path, headers=auth(token),
                           files=files).status_code == 403, path


@pytest.mark.parametrize("bad_id", [
    "../../etc/passwd", "a" * 31, "a" * 33, "A" * 32, "é" * 32, "g" * 32,
    "..%2f" + "a" * 28,
])
def test_download_rejects_malformed_report_ids(client, bad_id):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    token = token_for(client, "geo@example.com")

    response = client.get(f"/download-report/{bad_id}", headers=auth(token))
    assert response.status_code in (400, 404)


def test_download_of_unknown_well_formed_id_is_404(client):
    make_user("geo@example.com", UserRole.GEOLOGIST)
    token = token_for(client, "geo@example.com")

    assert client.get("/download-report/" + "0" * 32,
                      headers=auth(token)).status_code == 404
