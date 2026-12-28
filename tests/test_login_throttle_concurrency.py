"""Login-throttle concurrency: a successful login must never erase the
failures of other attempts that are still in flight.

The first group drives the throttle functions directly so the
interleavings are deterministic; the last tests add real threads.
"""

import threading

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.auth import database, login_throttle
from backend.auth.login_throttle import (
    begin_login_attempt,
    record_login_failure,
    record_login_success,
)

from conftest import PASSWORD, login, make_user, new_client

EMAIL = "geo@example.com"
IP = "203.0.113.7"
WRONG = "definitely-wrong-1"

ACCOUNT_LIMIT = login_throttle.SCOPE_LIMITS["account"]


def call(function, email=EMAIL, ip=IP):
    with Session(database.engine) as session:
        return function(session, email, ip)


def state(scope):
    with database.engine.connect() as connection:
        row = connection.execute(
            text("SELECT failed_attempts, pending_attempts, locked_until "
                 "FROM login_throttles WHERE scope = :scope"),
            {"scope": scope},
        ).first()

    return None if row is None else tuple(row)


def fail_fully(email=EMAIL, ip=IP):
    """One complete failed login: reserve, then finalise."""

    assert call(begin_login_attempt, email, ip).is_locked is False
    call(record_login_failure, email, ip)


# ----------------------------------------------- deterministic interleaving

def test_reservation_is_counted_and_pending_until_finalised():
    assert call(begin_login_attempt).is_locked is False
    assert state("account") == (1, 1, None)

    call(record_login_failure)
    assert state("account") == (1, 0, None)


def test_success_does_not_erase_a_concurrent_in_flight_failure():
    # Attacker's guess is reserved first and is still verifying ...
    call(begin_login_attempt)
    # ... when the real user's attempt is reserved and succeeds.
    call(begin_login_attempt)
    call(record_login_success)

    # The attacker's attempt is still counted (old code deleted the row).
    assert state("account") == (1, 1, None)

    # It then fails: the failure is recorded, nothing was lost.
    call(record_login_failure)
    assert state("account") == (1, 0, None)


def test_success_still_clears_failures_that_were_already_finalised():
    for _ in range(ACCOUNT_LIMIT - 1):
        fail_fully()

    assert state("account")[0] == ACCOUNT_LIMIT - 1

    call(begin_login_attempt)
    call(record_login_success)

    assert state("account") is None


def test_success_keeps_only_in_flight_attempts_not_finalised_ones():
    for _ in range(2):
        fail_fully()

    call(begin_login_attempt)   # attacker, in flight
    call(begin_login_attempt)   # real user
    call(record_login_success)

    assert state("account") == (1, 1, None)


def test_in_flight_failures_stay_counted_after_a_success():
    # limit-2 finalised failures + 2 in flight + the user's own attempt
    for _ in range(ACCOUNT_LIMIT - 3):
        fail_fully()

    call(begin_login_attempt)   # attacker 1
    call(begin_login_attempt)   # attacker 2
    call(begin_login_attempt)   # real user
    call(record_login_success)  # clears finalised, keeps the two in flight

    assert state("account") == (2, 2, None)

    call(record_login_failure)
    call(record_login_failure)

    # Exactly the two real failures remain (below the limit: not locked).
    assert state("account") == (2, 0, None)


def test_success_never_lifts_a_lock_written_by_concurrent_failures():
    for _ in range(ACCOUNT_LIMIT - 2):
        fail_fully()

    call(begin_login_attempt)    # real user's own attempt (limit-1)
    call(begin_login_attempt)    # attacker reaches the limit
    call(record_login_failure)   # attacker's failure writes the lock

    assert state("account")[2] is not None

    call(record_login_success)   # the user's password was correct

    failed, pending, locked_until = state("account")
    assert locked_until is not None, "the lock must survive the success"
    assert pending == 0
    assert call(begin_login_attempt).is_locked is True


def test_success_for_one_account_never_touches_another_account():
    fail_fully("victim@example.com", "198.51.100.1")
    fail_fully("victim@example.com", "198.51.100.2")

    call(begin_login_attempt, "mine@example.com", "198.51.100.3")
    call(record_login_success, "mine@example.com", "198.51.100.3")

    with database.engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT failed_attempts FROM login_throttles "
            "WHERE scope = 'account'")).fetchall()

    assert rows == [(2,)]


def test_ip_counter_keeps_other_attempts_failures_across_a_success():
    for _ in range(3):
        fail_fully(email="other@example.com")

    call(begin_login_attempt, "mine@example.com", IP)
    call(record_login_success, "mine@example.com", IP)

    assert state("ip") == (3, 0, None)


def test_ip_pending_is_released_by_success_and_failure():
    call(begin_login_attempt)
    call(begin_login_attempt, "b@example.com", IP)

    call(record_login_success)
    call(record_login_failure, "b@example.com", IP)

    assert state("ip") == (1, 0, None)


def test_account_and_ip_limits_are_unchanged():
    assert login_throttle.SCOPE_LIMITS == {
        "account": login_throttle.LOGIN_ACCOUNT_MAX_FAILURES,
        "ip": login_throttle.LOGIN_IP_MAX_FAILURES,
    }

    for _ in range(ACCOUNT_LIMIT):
        fail_fully()

    assert call(begin_login_attempt).is_locked is True


# ------------------------------------------------------- real concurrency

def run_threads(targets):
    threads = [threading.Thread(target=target) for target in targets]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=60)
        assert not thread.is_alive(), "worker thread hung"


def test_success_racing_with_in_flight_failures_loses_nothing():
    """
    A success commits while several failures are reserved but not yet
    finalised. Afterwards every one of those failures must still be
    counted, with no pending reservation left over.
    """

    failures = 3                       # + the user's own = 4 < limit
    assert failures + 1 < ACCOUNT_LIMIT

    all_reserved = threading.Barrier(failures + 1)
    success_done = threading.Event()
    errors = []

    def attacker():
        try:
            assert call(begin_login_attempt).is_locked is False
            all_reserved.wait(timeout=30)       # everyone is in flight
            assert success_done.wait(timeout=30)
            call(record_login_failure)
        except Exception as error:               # surfaced after join
            errors.append(error)

    def user():
        try:
            assert call(begin_login_attempt).is_locked is False
            all_reserved.wait(timeout=30)
            call(record_login_success)
        except Exception as error:
            errors.append(error)
        finally:
            success_done.set()

    run_threads([attacker] * failures + [user])

    assert errors == []
    assert state("account") == (failures, 0, None)


def test_concurrent_failures_and_successes_keep_counters_consistent():
    """Many mixed attempts at once: no lost updates, nothing left pending."""

    failures, successes = 4, 6
    barrier = threading.Barrier(failures + successes)
    errors = []

    def attempt(succeeds):
        def run():
            try:
                barrier.wait(timeout=30)
                status = call(begin_login_attempt)

                if status.is_locked:
                    return

                if succeeds:
                    call(record_login_success)
                else:
                    call(record_login_failure)
            except Exception as error:
                errors.append(error)

        return run

    run_threads(
        [attempt(False) for _ in range(failures)]
        + [attempt(True) for _ in range(successes)]
    )

    assert errors == []

    for scope in ("account", "ip"):
        row = state(scope)

        if row is not None:
            failed, pending, _ = row
            assert pending == 0, (scope, row)
            assert failed >= 0, (scope, row)


def test_http_level_concurrent_success_and_failures_never_corrupt_state():
    make_user(EMAIL)
    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(5)

    def attempt(index, password):
        worker = new_client(f"203.0.113.{index + 20}")
        barrier.wait(timeout=30)
        status = login(worker, EMAIL, password).status_code

        with lock:
            results.append(status)

    run_threads(
        [lambda i=i: attempt(i, WRONG) for i in range(4)]
        + [lambda: attempt(10, PASSWORD)]
    )

    assert sorted(results).count(200) == 1
    assert results.count(401) == 4

    with database.engine.connect() as connection:
        leftovers = connection.execute(text(
            "SELECT COUNT(*) FROM login_throttles "
            "WHERE pending_attempts <> 0")).scalar()

    assert leftovers == 0


# ------------------------------- exhaustive deterministic interleavings

import itertools  # noqa: E402


def _orderings():
    """Every order of: bA(begin A) fA(A fails) bB(begin B) sB(B succeeds)
    in which each attempt begins before it finishes."""

    events = ("bA", "fA", "bB", "sB")

    for order in itertools.permutations(events):
        if order.index("bA") < order.index("fA") and \
           order.index("bB") < order.index("sB"):
            yield order


@pytest.mark.parametrize("order", list(_orderings()), ids="-".join)
def test_every_failure_success_interleaving_is_correct(order):
    """
    A guesses wrongly, B (the real user) succeeds, on the same account.

    * If A's failure was already finalised when B's success commits, the
      success clears it (documented policy).
    * If A was still in flight, A's failure must survive the success.
    * Never anything left pending, never a lost or invented failure.
    """

    actions = {
        "bA": lambda: call(begin_login_attempt),
        "fA": lambda: call(record_login_failure),
        "bB": lambda: call(begin_login_attempt),
        "sB": lambda: call(record_login_success),
    }

    for event in order:
        actions[event]()

    expected_failures = 1 if order.index("sB") < order.index("fA") else 0
    row = state("account")

    if expected_failures == 0:
        assert row is None or row[:2] == (0, 0), (order, row)
    else:
        assert row == (1, 0, None), (order, row)


def test_failures_after_a_success_count_from_zero():
    call(begin_login_attempt)
    call(record_login_success)
    assert state("account") is None

    for expected in range(1, ACCOUNT_LIMIT):
        fail_fully()
        assert state("account")[0] == expected


def test_overlapping_failures_can_still_reach_the_lockout_after_a_success():
    # A success must not "refund" attempts that are in flight: after it,
    # the account locks at exactly the configured number of failures.
    call(begin_login_attempt)                 # user
    for _ in range(ACCOUNT_LIMIT - 1):
        call(begin_login_attempt)             # in-flight guesses
    call(record_login_success)

    assert state("account") == (ACCOUNT_LIMIT - 1, ACCOUNT_LIMIT - 1, None)

    for _ in range(ACCOUNT_LIMIT - 1):
        call(record_login_failure)

    assert state("account") == (ACCOUNT_LIMIT - 1, 0, None)
    fail_fully()
    assert call(begin_login_attempt).is_locked is True


def test_a_crash_while_verifying_does_not_leave_a_pending_reservation(
        lenient_client, monkeypatch):
    make_user(EMAIL)

    def explode(*args, **kwargs):
        raise RuntimeError("hasher crashed")

    monkeypatch.setattr("backend.auth.routes.verify_and_update_password",
                        explode)

    response = login(lenient_client, EMAIL)

    assert response.status_code == 500
    assert state("account") == (1, 0, None)   # counted as a failure, not pending
    assert state("ip") == (1, 0, None)
