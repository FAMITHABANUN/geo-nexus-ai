import hashlib
import hmac
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.auth.config import LOGIN_THROTTLE_HMAC_KEY
from backend.auth.login_throttle import get_client_ip
from backend.auth.models import PasswordResetRequest


EMAIL_COOLDOWN_SECONDS = 60
EMAIL_MAX_REQUESTS_PER_HOUR = 5
IP_MAX_REQUESTS_PER_HOUR = 20
REQUEST_WINDOW = timedelta(hours=1)
RETENTION_WINDOW = timedelta(hours=24)


class PasswordResetStorageUnavailable(RuntimeError):
    """Raised when reset-rate-limit storage is unavailable."""


@dataclass(frozen=True)
class PasswordResetThrottleStatus:
    allowed: bool
    retry_after: int = 0


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _digest(scope: str, value: str) -> str:
    message = f"password-reset-{scope}:{value}".encode("utf-8")
    return hmac.new(
        LOGIN_THROTTLE_HMAC_KEY.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()


def _begin_reset_transaction(db: Session, lock_keys) -> None:
    """Acquire transaction-scoped locks for reset limits on PostgreSQL."""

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

    raise RuntimeError("Unsupported database dialect for password-reset limits.")


def check_password_reset_limit(
    db: Session,
    normalized_email: str,
    request,
) -> PasswordResetThrottleStatus:
    """Atomically record and enforce email and IP reset-request limits."""

    email_digest = _digest("email", normalized_email)
    ip_digest = _digest("ip", get_client_ip(request))

    for attempt in range(3):
        try:
            _begin_reset_transaction(db, [
                f"reset-email:{email_digest}",
                f"reset-ip:{ip_digest}",
            ])

            now = _utc_now()
            hour_ago = now - REQUEST_WINDOW
            retention_cutoff = now - RETENTION_WINDOW

            email_times = db.execute(
                select(PasswordResetRequest.created_at).where(
                    PasswordResetRequest.email_digest == email_digest,
                    PasswordResetRequest.created_at > hour_ago,
                ).order_by(PasswordResetRequest.created_at.asc())
            ).scalars().all()

            ip_count = db.execute(
                select(func.count(PasswordResetRequest.id)).where(
                    PasswordResetRequest.ip_digest == ip_digest,
                    PasswordResetRequest.created_at > hour_ago,
                )
            ).scalar_one()

            retry_values = []

            if email_times:
                cooldown_end = email_times[-1] + timedelta(
                    seconds=EMAIL_COOLDOWN_SECONDS
                )
                if cooldown_end > now:
                    retry_values.append(
                        max(1, int((cooldown_end - now).total_seconds()))
                    )

            if len(email_times) >= EMAIL_MAX_REQUESTS_PER_HOUR:
                limit_end = email_times[0] + REQUEST_WINDOW
                if limit_end > now:
                    retry_values.append(
                        max(1, int((limit_end - now).total_seconds()))
                    )

            if ip_count >= IP_MAX_REQUESTS_PER_HOUR:
                oldest_ip_time = db.execute(
                    select(PasswordResetRequest.created_at).where(
                        PasswordResetRequest.ip_digest == ip_digest,
                        PasswordResetRequest.created_at > hour_ago,
                    ).order_by(PasswordResetRequest.created_at.asc()).limit(1)
                ).scalar_one()

                limit_end = oldest_ip_time + REQUEST_WINDOW
                if limit_end > now:
                    retry_values.append(
                        max(1, int((limit_end - now).total_seconds()))
                    )

            db.execute(
                delete(PasswordResetRequest).where(
                    PasswordResetRequest.created_at < retention_cutoff
                )
            )

            if retry_values:
                db.commit()
                return PasswordResetThrottleStatus(
                    allowed=False,
                    retry_after=max(retry_values),
                )

            db.add(
                PasswordResetRequest(
                    email_digest=email_digest,
                    ip_digest=ip_digest,
                    created_at=now,
                )
            )
            db.commit()

            return PasswordResetThrottleStatus(allowed=True)

        except OperationalError as error:
            db.rollback()
            if attempt == 2:
                raise PasswordResetStorageUnavailable() from error
            time.sleep(0.05 * (attempt + 1))

        except Exception:
            db.rollback()
            raise

    raise PasswordResetStorageUnavailable()
