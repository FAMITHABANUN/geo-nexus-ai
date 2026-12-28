
from datetime import datetime, timedelta, timezone

import jwt

from backend.auth.config import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)


def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None
) -> str:
    """
    Create a signed JWT access token.
    """

    if not isinstance(data, dict):
        raise ValueError("Token data must be a dictionary.")

    if expires_delta is not None and expires_delta.total_seconds() <= 0:
        raise ValueError("Token expiration must be positive.")

    to_encode = data.copy()

    # Prevent callers from overriding security-sensitive claims.
    to_encode.pop("exp", None)
    to_encode.pop("iat", None)

    if "sub" not in to_encode:
        raise ValueError("Token data must include a subject.")

    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode.update({
        "exp": expire,
        "iat": now,
    })

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt
