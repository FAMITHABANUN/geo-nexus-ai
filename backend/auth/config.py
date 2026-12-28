
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


# Locate the project root
BASE_DIR = Path(__file__).resolve().parents[2]

# Load environment variables from the project root
ENV_FILE = BASE_DIR / ".env"
load_dotenv(ENV_FILE)


class ConfigurationError(RuntimeError):
    """Raised at start-up when required configuration is missing/invalid."""


GENERATE_SECRET_HINT = (
    "Generate a strong random value with:\n"
    "    python -c \"import secrets; print(secrets.token_hex(32))\"\n"
    "and set it in your .env file (see .env.example)."
)

MIN_SECRET_BYTES = 32

# Obvious placeholder text that must never be accepted as a real secret.
_PLACEHOLDER_SECRETS = frozenset({
    "changeme", "change-me", "change_me", "replace-me", "replace_me",
    "your-secret-key", "your_secret_key", "your-secret", "secret",
    "placeholder", "example", "xxxxxxxx",
})


def require_secret(name: str) -> str:
    """
    Read a required secret from the environment.

    Fails at start-up with an explicit message when the variable is
    missing, blank, a known placeholder, or shorter than 32 bytes.
    The value itself is never included in an error message.
    """

    value = os.getenv(name)

    if value is None or not value.strip():
        raise ConfigurationError(
            f"{name} is missing or empty. It is required.\n"
            f"{GENERATE_SECRET_HINT}"
        )

    if value != value.strip():
        raise ConfigurationError(
            f"{name} has leading or trailing whitespace. Remove it "
            f"(quotes are not needed in .env files)."
        )

    if (
        value.lower() in _PLACEHOLDER_SECRETS
        or len(set(value)) == 1
    ):
        raise ConfigurationError(
            f"{name} still contains a placeholder value.\n"
            f"{GENERATE_SECRET_HINT}"
        )

    if len(value.encode("utf-8")) < MIN_SECRET_BYTES:
        raise ConfigurationError(
            f"{name} must contain at least {MIN_SECRET_BYTES} UTF-8 "
            f"bytes.\n{GENERATE_SECRET_HINT}"
        )

    return value


# Optional Google Identity Services Web Client ID.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()


# JWT configuration
# HS256 needs a key at least as long as the hash output (32 bytes).
SECRET_KEY = require_secret("GEO_NEXUS_SECRET_KEY")

ALGORITHM = "HS256"


# Login brute-force protection configuration. The HMAC key makes the
# stored e-mail / IP digests unusable by anyone who only has the database.
LOGIN_THROTTLE_HMAC_KEY = require_secret(
    "GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY"
)


def get_positive_int_setting(name: str, default: int) -> int:
    """Read a positive integer environment setting safely."""

    value = os.getenv(name, str(default))

    try:
        parsed_value = int(value)
    except ValueError as error:
        raise RuntimeError(
            f"{name} must be a positive integer."
        ) from error

    if parsed_value < 1:
        raise RuntimeError(
            f"{name} must be a positive integer."
        )

    return parsed_value


ACCESS_TOKEN_EXPIRE_MINUTES = get_positive_int_setting(
    "GEO_NEXUS_ACCESS_TOKEN_EXPIRE_MINUTES",
    30
)


LOGIN_ACCOUNT_MAX_FAILURES = get_positive_int_setting(
    "GEO_NEXUS_LOGIN_ACCOUNT_MAX_FAILURES",
    5
)

LOGIN_IP_MAX_FAILURES = get_positive_int_setting(
    "GEO_NEXUS_LOGIN_IP_MAX_FAILURES",
    20
)

LOGIN_WINDOW_MINUTES = get_positive_int_setting(
    "GEO_NEXUS_LOGIN_WINDOW_MINUTES",
    15
)

LOGIN_LOCKOUT_MINUTES = get_positive_int_setting(
    "GEO_NEXUS_LOGIN_LOCKOUT_MINUTES",
    15
)


# Browser origins allowed to call the API (comma-separated).
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "GEO_NEXUS_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

if "*" in CORS_ORIGINS:
    raise RuntimeError(
        "GEO_NEXUS_CORS_ORIGINS must list explicit origins; "
        "'*' is not allowed because credentials are enabled."
    )


# Optional storage overrides (used by the isolated test suite).
# When unset, the original project-relative locations are used.
DATABASE_PATH_OVERRIDE = os.getenv("GEO_NEXUS_DATABASE_PATH")
UPLOAD_DIR_OVERRIDE = os.getenv("GEO_NEXUS_UPLOAD_DIR")
REPORT_DIR_OVERRIDE = os.getenv("GEO_NEXUS_REPORT_DIR")

# Trusted frontend origin used in password-reset emails.
PASSWORD_RESET_FRONTEND_URL = os.getenv(
    "GEO_NEXUS_FRONTEND_URL",
    "http://localhost:5173"
).strip().rstrip("/")

_parsed_reset_url = urlsplit(PASSWORD_RESET_FRONTEND_URL)

if (
    _parsed_reset_url.scheme not in ("http", "https")
    or not _parsed_reset_url.netloc
    or _parsed_reset_url.username
    or _parsed_reset_url.password
    or _parsed_reset_url.query
    or _parsed_reset_url.fragment
    or _parsed_reset_url.path not in ("", "/")
):
    raise RuntimeError(
        "GEO_NEXUS_FRONTEND_URL must be a trusted HTTP(S) frontend origin."
    )
