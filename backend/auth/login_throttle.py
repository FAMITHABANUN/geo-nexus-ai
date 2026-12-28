"""Persistent login-throttle helpers for brute-force protection.

Design
------
Two independent counters are kept in the existing ``login_throttles``
table: one per account and one per client IP. Both are keyed by
HMAC-SHA256 digests, so raw email addresses and IP addresses are never
stored.

Attempts are *reserved before* the password is verified:

1. ``begin_login_attempt`` runs in one ``BEGIN IMMEDIATE`` transaction.
   If either scope is locked the attempt is refused. Otherwise both
   counters are incremented. Because SQLite serialises writers, N
   concurrent requests can never obtain more than the configured number
   of attempts (verifying first and recording afterwards would let every
   in-flight request through).
2. ``record_login_failure`` finalises a failed attempt and starts the
   lockout once a counter has reached its maximum.
3. ``record_login_success`` clears the account's *finalised* failures
   and gives back this attempt's own IP reservation. It never touches
   another account's state and never lowers failures already recorded
   for the IP.

Concurrency rule for successes
------------------------------
Every row has ``failed_attempts`` (all attempts counted against the
limit) and ``pending_attempts`` (the subset that was reserved but whose
outcome is not known yet, i.e. requests still verifying a password).
A successful login resets the account counter to the number of
*other* attempts that are still pending. Failed attempts that are in
flight when a concurrent success commits therefore stay counted, so a
success can never erase them. If the account was locked in the meantime,
the success only releases its own reservation and the lock is kept.

Expiry rules (per scope):
* a lock is active while ``locked_until`` is in the future;
* once a lock has expired the counter starts again from zero;
* once ``LOGIN_WINDOW_MINUTES`` have passed since the first failure the
  counter starts again from zero.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import math
import random
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    delete,
    insert,
    or_,
    select,
    update,
    text,
)
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.auth.config import (
    LOGIN_ACCOUNT_MAX_FAILURES,
    LOGIN_IP_MAX_FAILURES,
    LOGIN_LOCKOUT_MINUTES,
    LOGIN_THROTTLE_HMAC_KEY,
    LOGIN_WINDOW_MINUTES,
)


THROTTLE_METADATA = MetaData()

login_throttles = Table(
    "login_throttles",
    THROTTLE_METADATA,
    Column("id", Integer, primary_key=True),
    Column("scope", String(16), nullable=False),
    Column("key_digest", String(64), nullable=False),
    Column("failed_attempts", Integer, nullable=False, default=0),
    Column(
        "pending_attempts",
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    ),
    Column("window_started_at", DateTime, nullable=False),
    Column("locked_until", DateTime, nullable=True),
    Column("created_at", DateTime, nullable=False),
    Column("updated_at", DateTime, nullable=False),
    CheckConstraint(
        "scope IN ('account', 'ip')",
        name="ck_login_throttles_scope"
    ),
    UniqueConstraint(
        "scope",
        "key_digest",
        name="uq_login_throttles_scope_key_digest"
    ),
    Index(
        "ix_login_throttles_locked_until",
        "locked_until"
    ),
)


SCOPE_LIMITS = {
    "account": LOGIN_ACCOUNT_MAX_FAILURES,
    "ip": LOGIN_IP_MAX_FAILURES,
}

# Probability of pruning expired rows during an attempt, so records
# created by many different emails/IPs cannot grow without bound.
PRUNE_PROBABILITY = 0.02


class ThrottleStorageUnavailable(Exception):
    """Raised when SQLite cannot safely read or update throttle state."""


@dataclass(frozen=True)
class ThrottleStatus:
    is_locked: bool
    retry_after: int = 0


def _utc_now() -> datetime:
    """Return a naive UTC time for SQLite's DATETIME representation."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


def _as_naive_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    return value


def _key_digest(scope: str, value: str) -> str:
    message = f"{scope}:{value}".encode("utf-8")

    return hmac.new(
        LOGIN_THROTTLE_HMAC_KEY.encode("utf-8"),
        message,
        hashlib.sha256
    ).hexdigest()


def _get_scope_keys(
    normalized_email: str,
    client_ip: str
) -> list[tuple[str, str]]:
    return [
        ("account", _key_digest("account", normalized_email)),
        ("ip", _key_digest("ip", client_ip)),
    ]


def get_client_ip(request: Request | None) -> str:
    """
    Use the direct peer address; forwarded headers are never trusted.

    IPv4-mapped IPv6 addresses are folded to IPv4, and IPv6 clients are
    grouped by their /64 network so that one host cannot dodge the IP
    limit by rotating addresses inside its own prefix. When running
    behind a reverse proxy, configure the ASGI server (for example
    ``uvicorn --proxy-headers --forwarded-allow-ips=<proxy ip>``) so the
    peer address is the real client.
    """

    if not (request and request.client and request.client.host):
        return "unknown"

    host = request.client.host

    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host[:64]

    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)

        network = ipaddress.ip_network(f"{address}/64", strict=False)
        return str(network)

    return str(address)


def _retry_after(locked_until: datetime, now: datetime) -> int:
    seconds = (locked_until - now).total_seconds()
    return max(1, math.ceil(seconds))


@dataclass
class _Counter:
    """A row's state after applying lock and window expiry rules."""

    row_id: int | None
    failed_attempts: int
    window_started_at: datetime | None
    locked_until: datetime | None
    pending_attempts: int = 0

    @property
    def is_fresh(self) -> bool:
        return self.row_id is None or self.failed_attempts == 0


def _load_counter(
    db: Session,
    scope: str,
    digest: str,
    now: datetime
) -> _Counter:
    row = db.execute(
        select(login_throttles).where(
            login_throttles.c.scope == scope,
            login_throttles.c.key_digest == digest
        )
    ).mappings().first()

    if row is None:
        return _Counter(None, 0, None, None)

    locked_until = _as_naive_utc(row["locked_until"])
    window_started_at = _as_naive_utc(row["window_started_at"])

    # Active lock: keep as is.
    if locked_until and locked_until > now:
        return _Counter(
            row["id"],
            row["failed_attempts"],
            window_started_at,
            locked_until,
            row["pending_attempts"]
        )

    # Expired lock, or failure window elapsed: the counter starts over.
    if (
        locked_until is not None
        or now - window_started_at >= timedelta(minutes=LOGIN_WINDOW_MINUTES)
    ):
        return _Counter(row["id"], 0, None, None)

    return _Counter(
        row["id"],
        row["failed_attempts"],
        window_started_at,
        None,
        row["pending_attempts"]
    )


def _store_counter(
    db: Session,
    scope: str,
    digest: str,
    counter: _Counter,
    now: datetime
) -> None:
    if counter.row_id is None:
        db.execute(
            insert(login_throttles).values(
                scope=scope,
                key_digest=digest,
                failed_attempts=counter.failed_attempts,
                pending_attempts=counter.pending_attempts,
                window_started_at=counter.window_started_at or now,
                locked_until=counter.locked_until,
                created_at=now,
                updated_at=now
            )
        )
        return

    db.execute(
        update(login_throttles)
        .where(login_throttles.c.id == counter.row_id)
        .values(
            failed_attempts=counter.failed_attempts,
            pending_attempts=counter.pending_attempts,
            window_started_at=counter.window_started_at or now,
            locked_until=counter.locked_until,
            updated_at=now
        )
    )


def _begin_immediate(db: Session, lock_keys=()) -> None:
    """Start a serialized transaction for the active database dialect."""

    db.rollback()
    connection = db.connection()
    if connection.dialect.name == "sqlite":
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        return
    if connection.dialect.name == "postgresql":
        for lock_key in sorted(set(lock_keys)):
            connection.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                {"key": lock_key},
            )
        return
    raise RuntimeError("Unsupported database dialect for login throttling.")


def _run_write_transaction(callback):
    for attempt in range(3):
        try:
            return callback()
        except OperationalError as error:
            if attempt == 2:
                raise ThrottleStorageUnavailable() from error

            time.sleep(0.05 * (attempt + 1))


def _prune_expired(db: Session, now: datetime) -> None:
    window_cutoff = now - timedelta(minutes=LOGIN_WINDOW_MINUTES)

    db.execute(
        delete(login_throttles).where(
            or_(
                login_throttles.c.locked_until.is_(None),
                login_throttles.c.locked_until <= now
            ),
            login_throttles.c.window_started_at <= window_cutoff
        )
    )


def get_login_throttle_status(
    db: Session,
    normalized_email: str,
    client_ip: str
) -> ThrottleStatus:
    """Read-only view of the strongest current lock (no state changes)."""

    now = _utc_now()

    try:
        retry_values = []

        for scope, digest in _get_scope_keys(normalized_email, client_ip):
            counter = _load_counter(db, scope, digest, now)

            if counter.locked_until and counter.locked_until > now:
                retry_values.append(_retry_after(counter.locked_until, now))

        db.rollback()

        if retry_values:
            return ThrottleStatus(True, max(retry_values))

        return ThrottleStatus(False)

    except OperationalError as error:
        db.rollback()
        raise ThrottleStorageUnavailable() from error


def begin_login_attempt(
    db: Session,
    normalized_email: str,
    client_ip: str
) -> ThrottleStatus:
    """
    Atomically refuse the attempt when a scope is locked, otherwise
    reserve one attempt on both the account and the IP.
    """

    keys = _get_scope_keys(normalized_email, client_ip)

    def reserve():
        try:
            _begin_immediate(db, [f"{scope}:{digest}" for scope, digest in keys])
            now = _utc_now()

            if random.random() < PRUNE_PROBABILITY:
                _prune_expired(db, now)

            counters = {
                scope: _load_counter(db, scope, digest, now)
                for scope, digest in keys
            }

            retry_values = []

            for scope, digest in keys:
                counter = counters[scope]
                limit = SCOPE_LIMITS[scope]

                # Counter reached its maximum but the lock has not been
                # written yet (a concurrent attempt is still in flight).
                if (
                    counter.locked_until is None
                    and counter.failed_attempts >= limit
                ):
                    counter.locked_until = now + timedelta(
                        minutes=LOGIN_LOCKOUT_MINUTES
                    )
                    _store_counter(db, scope, digest, counter, now)

                if counter.locked_until and counter.locked_until > now:
                    retry_values.append(
                        _retry_after(counter.locked_until, now)
                    )

            if retry_values:
                db.commit()
                return ThrottleStatus(True, max(retry_values))

            for scope, digest in keys:
                counter = counters[scope]

                if counter.is_fresh:
                    counter.failed_attempts = 1
                    counter.pending_attempts = 1
                    counter.window_started_at = now
                    counter.locked_until = None
                else:
                    counter.failed_attempts += 1
                    counter.pending_attempts += 1

                _store_counter(db, scope, digest, counter, now)

            db.commit()
            return ThrottleStatus(False)

        except OperationalError:
            db.rollback()
            raise

    return _run_write_transaction(reserve)


def record_login_failure(
    db: Session,
    normalized_email: str,
    client_ip: str
) -> ThrottleStatus:
    """
    Finalise a failed attempt (already counted by ``begin_login_attempt``)
    and start the lockout for any scope that reached its maximum.
    """

    keys = _get_scope_keys(normalized_email, client_ip)

    def finalise():
        try:
            _begin_immediate(db, [f"{scope}:{digest}" for scope, digest in keys])
            now = _utc_now()
            retry_values = []

            for scope, digest in keys:
                counter = _load_counter(db, scope, digest, now)
                changed = False

                # The outcome of this reservation is now known.
                if counter.row_id is not None and counter.pending_attempts > 0:
                    counter.pending_attempts -= 1
                    changed = True

                if (
                    counter.row_id is not None
                    and counter.locked_until is None
                    and counter.failed_attempts >= SCOPE_LIMITS[scope]
                ):
                    counter.locked_until = now + timedelta(
                        minutes=LOGIN_LOCKOUT_MINUTES
                    )
                    changed = True

                if changed:
                    _store_counter(db, scope, digest, counter, now)

                if counter.locked_until and counter.locked_until > now:
                    retry_values.append(
                        _retry_after(counter.locked_until, now)
                    )

            db.commit()

            if retry_values:
                return ThrottleStatus(True, max(retry_values))

            return ThrottleStatus(False)

        except OperationalError:
            db.rollback()
            raise

    return _run_write_transaction(finalise)


def record_login_success(
    db: Session,
    normalized_email: str,
    client_ip: str
) -> None:
    """
    Reset the account's finalised failures and return this attempt's own
    reservations.

    Safe against concurrent failures: attempts that other requests have
    reserved but not finished yet (``pending_attempts``) stay counted, and
    an account lock written by concurrent failures is never lifted. IP
    failures from other attempts are never cleared.
    """

    account_digest = _key_digest("account", normalized_email)
    ip_digest = _key_digest("ip", client_ip)

    def release():
        try:
            _begin_immediate(db, [
                f"account:{account_digest}",
                f"ip:{ip_digest}",
            ])
            now = _utc_now()

            # Account: one serialised read-modify-write, no blind delete.
            account = _load_counter(db, "account", account_digest, now)

            if account.row_id is not None and account.failed_attempts > 0:
                own_released = max(account.pending_attempts - 1, 0)

                if account.locked_until and account.locked_until > now:
                    # Locked by concurrent failures: keep the lock and
                    # the failures, release only this attempt.
                    account.failed_attempts = max(
                        account.failed_attempts - 1, 0
                    )
                    account.pending_attempts = own_released
                    _store_counter(
                        db, "account", account_digest, account, now
                    )

                elif own_released == 0:
                    db.execute(
                        delete(login_throttles).where(
                            login_throttles.c.id == account.row_id
                        )
                    )

                else:
                    # Other attempts are still in flight: they remain
                    # counted; everything already finalised is cleared.
                    account.failed_attempts = own_released
                    account.pending_attempts = own_released
                    _store_counter(
                        db, "account", account_digest, account, now
                    )

            # IP: give back only this attempt's reservation.
            ip_counter = _load_counter(db, "ip", ip_digest, now)

            ip_changed = False

            if ip_counter.row_id is not None:
                if ip_counter.pending_attempts > 0:
                    ip_counter.pending_attempts -= 1
                    ip_changed = True

                if (
                    ip_counter.locked_until is None
                    and ip_counter.failed_attempts > 0
                ):
                    ip_counter.failed_attempts -= 1
                    ip_changed = True

            if ip_changed:
                _store_counter(db, "ip", ip_digest, ip_counter, now)

            db.commit()

        except OperationalError:
            db.rollback()
            raise

    _run_write_transaction(release)
