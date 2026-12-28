
import logging
import unicodedata

from pwdlib import PasswordHash

logger = logging.getLogger("geo_nexus.security")

# Use Argon2 for secure password hashing
password_hasher = PasswordHash.recommended()

# Upper bounds shared by schemas and the login endpoint so that
# oversized input never reaches the (deliberately slow) hasher.
MAX_PASSWORD_LENGTH = 128
MAX_EMAIL_LENGTH = 254


def normalize_email(email: str) -> str:
    """
    Canonical form used for storage, lookup and throttling keys.
    """
    return unicodedata.normalize("NFKC", email).strip().lower()


def hash_password(password: str) -> str:
    """
    Convert a plain-text password into a secure hash.
    """
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Verify a login password against its stored hash.

    A malformed or unsupported stored hash is treated as a failed
    verification instead of an internal error.
    """
    try:
        return password_hasher.verify(
            plain_password,
            hashed_password
        )
    except Exception:
        logger.warning("Password verification failed on an unreadable hash.")
        return False


def verify_and_update_password(
    plain_password: str,
    hashed_password: str
) -> tuple[bool, str | None]:
    """
    Verify a password and return an upgraded hash when the stored hash
    uses outdated Argon2 parameters.
    """
    try:
        return password_hasher.verify_and_update(
            plain_password,
            hashed_password
        )
    except Exception:
        logger.warning("Password verification failed on an unreadable hash.")
        return False, None
