"""Start-up configuration: required secrets fail fast with clear errors.

Each case imports ``backend.auth.config`` in a fresh interpreter with a
controlled environment, so the real project ``.env`` (if any) and the
test-suite's own variables never influence the result. Variables are
set to an empty string rather than removed, because python-dotenv does
not override a variable that is already present in the environment.
"""

import os
import secrets
import subprocess
import sys

import pytest

from conftest import PROJECT_ROOT

GOOD = secrets.token_hex(32)
OTHER = secrets.token_hex(32)


def load_config(secret_key=GOOD, hmac_key=OTHER, **extra):
    environment = {
        key: value for key, value in os.environ.items()
        if not key.startswith("GEO_NEXUS_")
    }
    environment["GEO_NEXUS_SECRET_KEY"] = secret_key
    environment["GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY"] = hmac_key
    environment.update(extra)

    return subprocess.run(
        [sys.executable, "-c", "import backend.auth.config"],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_valid_configuration_loads():
    result = load_config()

    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("value", [
    "", "   ", "short", "x" * 31, "changeme", "your-secret-key",
    "a" * 64, " " + "k" * 40,
])
def test_invalid_throttle_hmac_key_stops_startup_with_a_clear_message(value):
    result = load_config(hmac_key=value)

    assert result.returncode != 0
    assert "GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY" in result.stderr
    assert "ConfigurationError" in result.stderr


def test_missing_throttle_key_message_explains_how_to_generate_one():
    result = load_config(hmac_key="")

    assert "missing or empty" in result.stderr
    assert "python -c" in result.stderr
    assert ".env.example" in result.stderr


@pytest.mark.parametrize("value", ["", "short", "changeme"])
def test_invalid_jwt_secret_key_stops_startup(value):
    result = load_config(secret_key=value)

    assert result.returncode != 0
    assert "GEO_NEXUS_SECRET_KEY" in result.stderr


def test_error_messages_never_contain_the_secret_value():
    value = "short-but-secret"
    result = load_config(hmac_key=value)

    assert result.returncode != 0
    assert value not in result.stderr
    assert value not in result.stdout


def test_existing_optional_settings_still_work():
    result = load_config(
        GEO_NEXUS_LOGIN_ACCOUNT_MAX_FAILURES="7",
        GEO_NEXUS_CORS_ORIGINS="https://app.example.com",
    )

    assert result.returncode == 0, result.stderr


def test_wildcard_cors_origin_is_still_refused():
    result = load_config(GEO_NEXUS_CORS_ORIGINS="*")

    assert result.returncode != 0
    assert "GEO_NEXUS_CORS_ORIGINS" in result.stderr


def test_env_example_documents_required_variables_with_placeholders_only():
    text = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")

    for name in ("GEO_NEXUS_SECRET_KEY",
                 "GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY"):
        lines = [line for line in text.splitlines()
                 if line.startswith(name + "=")]
        assert lines == [name + "="], name

    assert "secrets.token_hex(32)" in text
