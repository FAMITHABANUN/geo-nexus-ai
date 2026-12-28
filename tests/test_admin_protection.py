"""12-13: last-administrator protection (API, database trigger,
concurrency)."""

import threading

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import database
from backend.auth.models import User, UserRole
from backend.auth.routes import _raise_for_admin_integrity_error
from fastapi import HTTPException

from conftest import auth, make_user, new_client, token_for


def active_admin_count():
    with database.engine.connect() as connection:
        return connection.execute(text(
            "SELECT COUNT(*) FROM users "
            "WHERE UPPER(role)='ADMINISTRATOR' AND is_active=1")).scalar()


def test_sole_admin_cannot_demote_or_deactivate_themselves(client):
    admin_id = make_user("admin@example.com", UserRole.ADMINISTRATOR)
    token = token_for(client, "admin@example.com")

    role = client.patch(f"/auth/users/{admin_id}/role",
                        headers=auth(token), json={"role": "researcher"})
    status = client.patch(f"/auth/users/{admin_id}/status",
                          headers=auth(token), json={"is_active": False})

    assert role.status_code == 400
    assert status.status_code == 400
    assert active_admin_count() == 1


def test_admin_can_demote_another_admin_but_not_the_last_one(client):
    first = make_user("a@example.com", UserRole.ADMINISTRATOR)
    second = make_user("b@example.com", UserRole.ADMINISTRATOR)
    token_a = token_for(client, "a@example.com")
    token_b = token_for(client, "b@example.com")

    demoted = client.patch(f"/auth/users/{second}/role",
                           headers=auth(token_a), json={"role": "geologist"})
    assert demoted.status_code == 200
    assert active_admin_count() == 1

    # b no longer has admin rights, a cannot remove itself.
    assert client.get("/auth/users", headers=auth(token_b)).status_code == 403
    assert client.patch(f"/auth/users/{first}/role", headers=auth(token_a),
                        json={"role": "researcher"}).status_code == 400


def test_database_trigger_blocks_demoting_last_active_admin():
    admin_id = make_user("a@example.com", UserRole.ADMINISTRATOR)

    for statement in (
        "UPDATE users SET role='RESEARCHER' WHERE id=:id",
        "UPDATE users SET is_active=0 WHERE id=:id",
        "DELETE FROM users WHERE id=:id",
    ):
        with pytest.raises(IntegrityError) as error:
            with database.engine.begin() as connection:
                connection.execute(text(statement), {"id": admin_id})
        assert "last_active_administrator" in str(error.value.orig)

    assert active_admin_count() == 1


def test_database_trigger_allows_changes_when_another_admin_remains():
    first = make_user("a@example.com", UserRole.ADMINISTRATOR)
    make_user("b@example.com", UserRole.ADMINISTRATOR)

    with database.engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET is_active=0 WHERE id=:id"), {"id": first})

    assert active_admin_count() == 1


def test_trigger_ignores_non_admin_and_already_inactive_admin_changes():
    make_user("a@example.com", UserRole.ADMINISTRATOR)
    researcher = make_user("r@example.com", UserRole.RESEARCHER)
    inactive_admin = make_user("old@example.com", UserRole.ADMINISTRATOR,
                               active=False)

    with database.engine.begin() as connection:
        connection.execute(text("UPDATE users SET is_active=0 WHERE id=:i"),
                           {"i": researcher})
        connection.execute(text("UPDATE users SET role='RESEARCHER' WHERE id=:i"),
                           {"i": inactive_admin})
        connection.execute(text("DELETE FROM users WHERE id=:i"),
                           {"i": researcher})

    assert active_admin_count() == 1


def test_integrity_error_translation_hides_sql_details():
    class FakeOrig(Exception):
        pass

    guarded = IntegrityError("UPDATE users ...", {}, FakeOrig("last_active_administrator"))
    with pytest.raises(HTTPException) as caught:
        _raise_for_admin_integrity_error(guarded, "fallback")
    assert caught.value.status_code == 400
    assert "UPDATE" not in caught.value.detail

    other = IntegrityError("INSERT secret_sql", {}, FakeOrig("UNIQUE constraint failed"))
    with pytest.raises(HTTPException) as caught:
        _raise_for_admin_integrity_error(other, "fallback")
    assert caught.value.status_code == 409
    assert caught.value.detail == "fallback"


@pytest.mark.parametrize("round_number", range(4))
def test_concurrent_mutual_deactivation_leaves_one_active_admin(round_number):
    first = make_user("a@example.com", UserRole.ADMINISTRATOR)
    second = make_user("b@example.com", UserRole.ADMINISTRATOR)

    setup = new_client("203.0.113.200")
    token_a = token_for(setup, "a@example.com")
    token_b = token_for(setup, "b@example.com")

    results = {}
    barrier = threading.Barrier(2)

    def act(name, token, target):
        worker = new_client("203.0.113.201")
        barrier.wait()
        response = worker.patch(f"/auth/users/{target}/status",
                                headers=auth(token), json={"is_active": False})
        results[name] = response.status_code

    threads = [
        threading.Thread(target=act, args=("a", token_a, second)),
        threading.Thread(target=act, args=("b", token_b, first)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert 200 in results.values()
    assert all(code in (200, 400, 403, 401) for code in results.values()), results
    assert list(results.values()).count(200) == 1, results
    assert active_admin_count() == 1


def test_concurrent_mutual_demotion_leaves_one_admin():
    first = make_user("a@example.com", UserRole.ADMINISTRATOR)
    second = make_user("b@example.com", UserRole.ADMINISTRATOR)

    setup = new_client("203.0.113.210")
    token_a = token_for(setup, "a@example.com")
    token_b = token_for(setup, "b@example.com")

    results = []
    barrier = threading.Barrier(2)

    def act(token, target):
        worker = new_client("203.0.113.211")
        barrier.wait()
        results.append(worker.patch(
            f"/auth/users/{target}/role", headers=auth(token),
            json={"role": "researcher"}).status_code)

    threads = [threading.Thread(target=act, args=(token_a, second)),
               threading.Thread(target=act, args=(token_b, first))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(200) == 1, results
    assert active_admin_count() == 1
