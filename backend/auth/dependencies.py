import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.auth.config import SECRET_KEY, ALGORITHM
from backend.auth.database import get_db
from backend.auth.models import User


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def _credentials_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def authenticate_token(token: str, db: Session) -> User:
    """
    Verify a JWT access token and return the authenticated user.

    This is the single implementation of bearer-token validation. It is
    used by the ``get_current_user`` dependency and by the upload
    middleware, so a token is judged identically in both places.

    The token must carry exp, iat, sub and tv (token version) claims.
    It is rejected (HTTP 401) when it is malformed, badly signed or
    expired, when the user is missing or inactive, or when the user's
    token_version has changed since the token was issued (password
    change, deactivation).
    """

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "iat", "sub"]}
        )

        user_id = int(payload["sub"])
        token_version = payload.get("tv")

        if user_id <= 0:
            raise _credentials_exception()

        if (
            not isinstance(token_version, int)
            or isinstance(token_version, bool)
        ):
            raise _credentials_exception()

    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise _credentials_exception()

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if (
        user is None
        or not user.is_active
        or user.token_version != token_version
    ):
        raise _credentials_exception()

    return user


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """Authenticate the request's bearer token (see authenticate_token)."""

    return authenticate_token(token, db)
