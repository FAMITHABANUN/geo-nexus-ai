"""3-7: account/IP throttling, lockout expiry, window reset, success reset,
concurrency, and privacy of stored throttle identifiers."""

import threading
from datetime import timedelta

import pytest
from sqlalchemy import text

from backend.auth import database, login_throttle

from conftest import PASSWORD, login, make_user, new_client

WRONG = "definitely-wrong-1"


@pytest.fixture()
def clock(monkeypatch):
    """Controllable UTC clock for the throttle module."""

    state = {"now": login_throttle._utc_now()}
    monkeypatch.setattr(login_throttle, "_utc_now", lambda: state["now"])

    def advance(**kwargs):
        state["now"] += timedelta(**kwargs)

    return advance


def rows():
    with database.engine.connect() as connection:
        return connection.execute(
            text("SELECT scope, failed_attempts, locked_until "
                 "FROM login_throttles ORDER BY scope")
        ).fetchall()


def test_account_locks_after_five_failures_with_retry_after(client):
    make_user("geo@example.com")

    statuses = [login(client, "geo@example.com", WRONG).status_code
                for _ in range(5)]
    assert statuses == [401] * 5

    locked = login(client, "geo@example.com", WRONG)
    assert locked.status_code == 429
    retry_after = int(locked.headers["retry-after"])
    assert 890 <= retry_after <= 900

    # Even the correct password is refused while locked.
    assert login(client, "geo@example.com", PASSWORD).status_code == 429


def test_unknown_accounts_lock_identically_so_existence_is_not_leaked(client):
    make_user("real@example.com")

    def probe(email):
        out = [login(client, email, WRONG).status_code for _ in range(7)]
        return out

    assert probe("real@example.com") == probe("ghost@example.com") == (
        [401] * 5 + [429] * 2
    )


def test_account_lock_does_not_affect_other_accounts(client):
    make_user("a@example.com")
    make_user("b@example.com")

    for _ in range(6):
        login(client, "a@example.com", WRONG)

    assert login(client, "b@example.com").status_code == 200


def test_ip_locks_after_twenty_failures_across_accounts():
    attacker = new_client("198.51.100.7")
    make_user("victim@example.com")

    for index in range(20):
        response = login(attacker, f"user{index}@example.com", WRONG)
        assert response.status_code == 401, index

    blocked = login(attacker, "fresh@example.com", WRONG)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0

    # Another source address is unaffected.
    other = new_client("198.51.100.8")
    assert login(other, "victim@example.com").status_code == 200


def test_forwarded_headers_cannot_bypass_ip_limit():
    attacker = new_client("198.51.100.9")

    for index in range(20):
        login(attacker, f"user{index}@example.com", WRONG)

    spoofed = attacker.post(
        "/auth/login",
        data={"username": "x@example.com", "password": WRONG},
        headers={"X-Forwarded-For": "10.9.8.7", "X-Real-IP": "10.9.8.7"},
    )
    assert spoofed.status_code == 429


def test_ipv6_clients_are_grouped_by_slash_64():
    first = new_client("2001:db8:abcd:12::1")
    second = new_client("2001:db8:abcd:12:ffff:ffff:ffff:ffff")

    for index in range(20):
        login(first, f"u{index}@example.com", WRONG)

    assert login(second, "z@example.com", WRONG).status_code == 429


def test_lockout_expiry_restores_access_and_resets_counters(client, clock):
    make_user("geo@example.com")

    for _ in range(5):
        login(client, "geo@example.com", WRONG)
    assert login(client, "geo@example.com", PASSWORD).status_code == 429

    clock(minutes=14, seconds=50)
    assert login(client, "geo@example.com", PASSWORD).status_code == 429

    clock(seconds=20)  # past 15 minutes
    assert login(client, "geo@example.com", PASSWORD).status_code == 200


def test_after_lockout_expiry_failures_start_from_zero(client, clock):
    make_user("geo@example.com")

    for _ in range(5):
        login(client, "geo@example.com", WRONG)

    clock(minutes=16)

    # A fresh budget of five attempts, not an instant re-lock.
    assert [login(client, "geo@example.com", WRONG).status_code
            for _ in range(5)] == [401] * 5
    assert login(client, "geo@example.com", WRONG).status_code == 429


def test_failure_window_expiry_resets_the_count(client, clock):
    make_user("geo@example.com")

    for _ in range(4):
        login(client, "geo@example.com", WRONG)

    clock(minutes=15, seconds=1)  # window elapsed

    for _ in range(4):
        assert login(client, "geo@example.com", WRONG).status_code == 401

    # Only 4 in the new window: still not locked.
    assert login(client, "geo@example.com", PASSWORD).status_code == 200


def test_failures_inside_the_window_accumulate(client, clock):
    make_user("geo@example.com")

    for _ in range(3):
        login(client, "geo@example.com", WRONG)

    clock(minutes=10)

    login(client, "geo@example.com", WRONG)
    login(client, "geo@example.com", WRONG)

    assert login(client, "geo@example.com", PASSWORD).status_code == 429


def test_success_resets_account_failures(client):
    make_user("geo@example.com")

    for _ in range(4):
        login(client, "geo@example.com", WRONG)

    assert login(client, "geo@example.com", PASSWORD).status_code == 200

    # Counter restarted: four more failures still don't lock.
    for _ in range(4):
        assert login(client, "geo@example.com", WRONG).status_code == 401
    assert login(client, "geo@example.com", PASSWORD).status_code == 200


def test_success_never_clears_ip_failures_of_other_attempts():
    attacker = new_client("192.0.2.55")
    make_user("mine@example.com")

    for index in range(19):
        login(attacker, f"user{index}@example.com", WRONG)

    # Attacker logs in to their own account: must NOT wipe the 19.
    assert login(attacker, "mine@example.com").status_code == 200

    assert login(attacker, "another@example.com", WRONG).status_code == 401  # 20th
    assert login(attacker, "another2@example.com", WRONG).status_code == 429


def test_successful_login_does_not_consume_ip_budget():
    host = new_client("192.0.2.60")
    make_user("geo@example.com")

    for _ in range(50):
        assert login(host, "geo@example.com").status_code == 200


def test_throttle_table_stores_only_hmac_digests(client):
    make_user("geo@example.com")
    login(client, "geo@example.com", WRONG)

    with database.engine.connect() as connection:
        data = connection.execute(
            text("SELECT scope, key_digest FROM login_throttles")
        ).fetchall()
        dump = repr(data)

    assert {scope for scope, _ in data} == {"account", "ip"}
    assert all(len(digest) == 64 for _, digest in data)
    assert "geo@example.com" not in dump
    assert "testclient" not in dump


def test_expired_rows_are_pruned(client, clock, monkeypatch):
    monkeypatch.setattr(login_throttle, "PRUNE_PROBABILITY", 1.0)

    login(client, "old@example.com", WRONG)
    assert len(rows()) == 2

    clock(minutes=20)
    login(client, "new@example.com", WRONG)

    # old@ rows (account and ip merged: ip is shared) are replaced/pruned.
    scopes = [r[0] for r in rows()]
    assert scopes.count("account") == 1


def test_concurrent_failures_never_exceed_the_limit():
    make_user("geo@example.com")
    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(24)

    def attempt(index):
        worker = new_client(f"203.0.113.{index + 1}")
        barrier.wait()
        status = login(worker, "geo@example.com", WRONG).status_code
        with lock:
            results.append(status)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(24)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(401) == 5, results
    assert results.count(429) == 19, results
    assert set(results) <= {401, 429}


def test_concurrent_attempts_on_one_ip_keep_counts_consistent():
    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(30)

    def attempt(index):
        worker = new_client("198.51.100.99")
        barrier.wait()
        status = login(worker, f"u{index}@example.com", WRONG).status_code
        with lock:
            results.append(status)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(30)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(401) == 20, results
    assert results.count(429) == 10, results


def test_throttle_storage_failure_fails_closed(client, monkeypatch):
    make_user("geo@example.com")

    def broken(*args, **kwargs):
        raise login_throttle.ThrottleStorageUnavailable()

    monkeypatch.setattr("backend.auth.routes.begin_login_attempt", broken)

    response = login(client, "geo@example.com")
    assert response.status_code == 503
    assert "Retry-After" in response.headers
