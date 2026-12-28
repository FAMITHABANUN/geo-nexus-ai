
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    status
)
from fastapi.security import OAuth2PasswordRequestForm
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token as google_id_token
import logging
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from backend.auth.database import get_db
from backend.auth.models import User, UserRole, PasswordResetToken, PasswordResetRequest
from backend.auth.schemas import (
    UserRegister,
    UserResponse,
    UserRoleUpdate,
    UserStatusUpdate,
    ProfileUpdate,
    PasswordChange,
    ForgotPasswordRequest,
    PasswordResetConfirm,
    GoogleLoginRequest
)
from backend.auth.security import (
    MAX_EMAIL_LENGTH,
    MAX_PASSWORD_LENGTH,
    hash_password,
    normalize_email,
    verify_and_update_password,
    verify_password,
)
from backend.auth.tokens import create_access_token
from backend.auth.dependencies import get_current_user
from backend.auth.permissions import ADMIN_ONLY
from backend.auth.email_service import send_welcome_email, send_password_reset_email
from backend.auth.config import PASSWORD_RESET_FRONTEND_URL, GOOGLE_CLIENT_ID
from backend.auth.password_reset import (
    PasswordResetStorageUnavailable,
    check_password_reset_limit,
)
from backend.auth.login_throttle import (
    ThrottleStorageUnavailable,
    begin_login_attempt,
    get_client_ip,
    record_login_failure,
    record_login_success,
)


logger = logging.getLogger("geo_nexus.auth")

LAST_ADMIN_TRIGGER_MESSAGE = "last_active_administrator"


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# Used only to make unknown-account checks take comparable Argon2 work.
DUMMY_PASSWORD_HASH = hash_password("geo-nexus-login-dummy-password")


# HELPER: COUNT ACTIVE ADMINISTRATORS

def get_active_admin_count(db: Session) -> int:
    return db.query(User).filter(
        User.role == UserRole.ADMINISTRATOR,
        User.is_active.is_(True)
    ).count()


# HELPER: SERIALIZE ADMINISTRATOR UPDATES

def begin_admin_update_transaction(
    db: Session,
    current_admin_id: int
) -> User:
    """
    Serialize administrator mutations before checking the active-admin count.

    SQLite uses BEGIN IMMEDIATE. PostgreSQL uses one transaction-scoped
    advisory lock shared by role and status changes.
    """

    try:
        db.rollback()
        connection = db.connection()
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        elif connection.dialect.name == "postgresql":
            connection.execute(
                text("SELECT pg_advisory_xact_lock(72623859790382856)")
            )
        else:
            raise RuntimeError("Unsupported database dialect for administrator updates.")

    except OperationalError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Administrator updates are temporarily busy. Please try again."
        ) from exc

    # Refresh objects loaded earlier by authentication dependencies.
    db.expire_all()

    fresh_admin = db.query(User).populate_existing().filter(
        User.id == current_admin_id
    ).first()

    # Revalidate permissions inside the locked transaction.
    if (
        fresh_admin is None
        or not fresh_admin.is_active
        or fresh_admin.role != UserRole.ADMINISTRATOR
    ):
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is no longer available."
        )

    return fresh_admin


# HELPER: TRANSLATE THE DATABASE LAST-ADMINISTRATOR GUARD

def _raise_for_admin_integrity_error(
    exc: IntegrityError,
    fallback_detail: str
):
    """
    The database trigger is the final guarantee that at least one active
    administrator always exists. Surface it as a clear 400 response and
    never expose raw SQL details.
    """

    if LAST_ADMIN_TRIGGER_MESSAGE in str(exc.orig):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one active administrator must remain."
        )

    logger.exception("Administrator update hit an integrity error.")

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=fallback_detail
    )


# USER REGISTRATION

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):

    normalized_email = normalize_email(str(user_data.email))

    existing_user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    new_user = User(
        full_name=user_data.full_name,
        email=normalized_email,
        password_hash=hash_password(user_data.password),
        role=UserRole.RESEARCHER,
        is_active=True,
        is_verified=False
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        # A concurrent registration with the same email won the race;
        # the unique index on lower(email) rejected this one.
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Account creation failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create the account."
        )

    background_tasks.add_task(
        send_welcome_email,
        normalized_email,
        new_user.full_name
    )

    return new_user



# PASSWORD RESET: REQUEST A RESET LINK

@router.post("/forgot-password")
def forgot_password(
    reset_data: ForgotPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    generic_message = (
        "If an account exists for that email, "
        "a password reset link will be sent."
    )

    normalized_email = normalize_email(str(reset_data.email))

    try:
        throttle = check_password_reset_limit(
            db,
            normalized_email,
            request,
        )
    except PasswordResetStorageUnavailable:
        logger.exception("Password-reset rate-limit storage unavailable.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password-reset service is temporarily unavailable.",
            headers={"Retry-After": "5"},
        )

    if not throttle.allowed:
        return {"message": generic_message}

    try:
        user = db.query(User).filter(
            User.email == normalized_email
        ).first()

        if user is None or not user.is_active:
            return {"message": generic_message}

        now = datetime.now(timezone.utc).replace(tzinfo=None)

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        # Invalidate previous unused reset tokens for this account.
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update(
            {"used_at": now},
            synchronize_session=False,
        )

        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=30),
        )

        db.add(reset_record)
        db.commit()

        reset_url = (
            f"{PASSWORD_RESET_FRONTEND_URL}/"
            f"?reset_token={quote(raw_token, safe='')}"
        )

        background_tasks.add_task(
            send_password_reset_email,
            user.email,
            user.full_name,
            reset_url,
        )

        return {"message": generic_message}

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Password-reset request could not be processed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password-reset service is temporarily unavailable.",
        )


# PASSWORD RESET: SET A NEW PASSWORD

@router.post("/reset-password")
def reset_password(
    reset_data: PasswordResetConfirm,
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    token_hash = hashlib.sha256(
        reset_data.token.encode("utf-8")
    ).hexdigest()

    try:
        # Serialize reset attempts so a token cannot be used concurrently.
        db.rollback()
        connection = db.connection()
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        elif connection.dialect.name == "postgresql":
            connection.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                {"key": f"password-reset-token:{token_hash}"},
            )
        else:
            raise RuntimeError("Unsupported database dialect for password reset.")

        reset_record = db.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        ).with_for_update().first()

        if reset_record is None:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password-reset link is invalid or expired.",
            )

        user = db.query(User).filter(
            User.id == reset_record.user_id
        ).first()

        if user is None or not user.is_active:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This password-reset link is invalid or expired.",
            )

        user.password_hash = hash_password(reset_data.new_password)

        # Revoke all existing access tokens for this account.
        user.token_version += 1

        # Consume this token and invalidate every other outstanding token.
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update(
            {"used_at": now},
            synchronize_session=False,
        )

        db.commit()

        return {
            "message": (
                "Password reset successful. Please sign in with your new password."
            )
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Password reset could not be completed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password-reset service is temporarily unavailable.",
        )

# USER LOGIN

def _throttle_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Login protection is temporarily unavailable.",
        headers={"Retry-After": "5"}
    )


def _too_many_attempts(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many login attempts. Please try again later.",
        headers={"Retry-After": str(retry_after)}
    )


@router.post("/login")
def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    normalized_email = normalize_email(form_data.username)
    client_ip = get_client_ip(request)

    # Reserve an attempt for the account and the IP (or refuse with 429).
    # The response is identical whether or not the account exists.
    try:
        throttle_status = begin_login_attempt(
            db,
            normalized_email,
            client_ip
        )
    except ThrottleStorageUnavailable:
        raise _throttle_unavailable()

    if throttle_status.is_locked:
        raise _too_many_attempts(throttle_status.retry_after)

    # Oversized input is rejected without running the slow hasher.
    input_is_oversized = (
        len(normalized_email) > MAX_EMAIL_LENGTH
        or len(form_data.password) > MAX_PASSWORD_LENGTH
    )

    user = None
    password_is_valid = False
    upgraded_hash = None

    if not input_is_oversized:
        try:
            user = db.query(User).filter(
                User.email == normalized_email
            ).first()

            # Unknown accounts still do comparable Argon2 work.
            password_is_valid, upgraded_hash = verify_and_update_password(
                form_data.password,
                user.password_hash if user else DUMMY_PASSWORD_HASH
            )
        except Exception:
            # The reserved attempt must not stay "in flight" forever:
            # count it as a failure, then let the error boundary answer.
            try:
                record_login_failure(db, normalized_email, client_ip)
            except ThrottleStorageUnavailable:
                pass

            raise

    if not user or not password_is_valid:

        try:
            record_login_failure(db, normalized_email, client_ip)
        except ThrottleStorageUnavailable:
            raise _throttle_unavailable()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Capture values before throttle transactions expire the instance.
    user_id = user.id
    token_version = user.token_version
    is_active = user.is_active

    if not is_active:

        try:
            record_login_failure(db, normalized_email, client_ip)
        except ThrottleStorageUnavailable:
            raise _throttle_unavailable()

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive."
        )

    try:
        record_login_success(db, normalized_email, client_ip)
    except ThrottleStorageUnavailable:
        raise _throttle_unavailable()

    # Opportunistically upgrade outdated password hash parameters.
    if upgraded_hash:
        try:
            db.query(User).filter(User.id == user_id).update(
                {User.password_hash: upgraded_hash}
            )
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            logger.warning("Password hash upgrade failed.", exc_info=True)

    access_token = create_access_token(
        data={"sub": str(user_id), "tv": token_version}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }




# GOOGLE SIGN-IN

@router.post("/google")
def google_login(
    payload: GoogleLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Verify a Google Identity Services ID token and issue a GEO NEXUS JWT.
    Existing account roles are preserved. New accounts are Researchers.
    """

    if not GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured on this server."
        )

    # Verify signature, expiry, issuer and audience with Google's library.
    try:
        claims = google_id_token.verify_oauth2_token(
            payload.credential,
            GoogleRequest(),
            GOOGLE_CLIENT_ID
        )
    except Exception as exc:
        logger.exception("Google ID token verification failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google Sign-In verification failed."
        )

    email = claims.get("email")
    email_verified = claims.get("email_verified")
    google_subject = claims.get("sub")

    if (
        not isinstance(email, str)
        or not email.strip()
        or email_verified not in (True, "true")
        or not isinstance(google_subject, str)
        or not google_subject
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account does not have a verified email."
        )

    normalized_email = normalize_email(email)

    if not normalized_email or len(normalized_email) > MAX_EMAIL_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is invalid."
        )

    user = db.query(User).filter(
        User.email == normalized_email
    ).first()

    if user is None:
        google_name = claims.get("name")
        if not isinstance(google_name, str) or not google_name.strip():
            google_name = email.split("@", 1)[0]

        # Google-created accounts receive no administrative privileges.
        user = User(
            full_name=" ".join(google_name.split())[:150],
            email=normalized_email,
            password_hash=hash_password(secrets.token_urlsafe(48)),
            role=UserRole.RESEARCHER,
            is_active=True,
            is_verified=True
        )
        db.add(user)

        try:
            db.commit()
            db.refresh(user)
        except IntegrityError:
            # Another request may have created the same email concurrently.
            db.rollback()
            user = db.query(User).filter(
                User.email == normalized_email
            ).first()

            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Unable to complete Google Sign-In. Please try again."
                )
        except SQLAlchemyError:
            db.rollback()
            logger.exception("Google account creation failed.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to create your account."
            )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive."
        )

    # A valid Google-verified email also verifies an existing matching account.
    if not user.is_verified:
        user.is_verified = True
        try:
            db.commit()
            db.refresh(user)
        except SQLAlchemyError:
            db.rollback()
            logger.exception("Google email verification update failed.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to verify your account."
            )

    access_token = create_access_token(
        data={"sub": str(user.id), "tv": user.token_version}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# CURRENT USER PROFILE

@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):

    return current_user


# UPDATE MY PROFILE

@router.patch(
    "/me",
    response_model=UserResponse
)
def update_my_profile(
    profile_data: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    current_user.full_name = profile_data.full_name

    try:
        db.commit()
        db.refresh(current_user)

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Profile update failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update your profile."
        )

    return current_user


# CHANGE MY PASSWORD

@router.post("/change-password")
def change_my_password(
    password_data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if not verify_password(
        password_data.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    if password_data.current_password == password_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from your current password."
        )

    current_user.password_hash = hash_password(
        password_data.new_password
    )

    # Invalidate every previously issued token for this user.
    current_user.token_version = User.token_version + 1

    try:
        db.commit()
        db.refresh(current_user)

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Password change failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to change your password."
        )

    # Issue a fresh token so the current session keeps working.
    new_access_token = create_access_token(
        data={
            "sub": str(current_user.id),
            "tv": current_user.token_version
        }
    )

    return {
        "message": "Password changed successfully.",
        "access_token": new_access_token,
        "token_type": "bearer"
    }


# ADMINISTRATOR: VIEW ALL USERS

@router.get(
    "/users",
    response_model=list[UserResponse]
)
def get_all_users(
    db: Session = Depends(get_db),
    current_admin: User = Depends(ADMIN_ONLY)
):

    users = db.query(User).order_by(
        User.id.asc()
    ).all()

    return users


# ADMINISTRATOR: CHANGE USER ROLE

@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse
)
def update_user_role(
    user_id: int,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(ADMIN_ONLY)
):

    # Acquire the write lock and refresh administrator permissions.
    current_admin = begin_admin_update_transaction(
        db,
        current_admin.id
    )

    # Fetch the target user after acquiring the lock.
    user = db.query(User).populate_existing().filter(
        User.id == user_id
    ).first()

    if not user:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    if user.id == current_admin.id:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own administrator role."
        )

    # PROTECT THE LAST ACTIVE ADMINISTRATOR

    if (
        user.role == UserRole.ADMINISTRATOR
        and user.is_active
        and role_data.role != UserRole.ADMINISTRATOR
    ):

        active_admins = get_active_admin_count(db)

        if active_admins <= 1:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the role of the last active administrator."
            )

    user.role = role_data.role

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError as exc:
        db.rollback()
        _raise_for_admin_integrity_error(exc, "Unable to update user role.")

    except SQLAlchemyError:
        db.rollback()
        logger.exception("User role update failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update user role."
        )

    return user


# ADMINISTRATOR: ACTIVATE OR DEACTIVATE USER

@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse
)
def update_user_status(
    user_id: int,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(ADMIN_ONLY)
):

    # Acquire the write lock and refresh administrator permissions.
    current_admin = begin_admin_update_transaction(
        db,
        current_admin.id
    )

    # Fetch the target user after acquiring the lock.
    user = db.query(User).populate_existing().filter(
        User.id == user_id
    ).first()

    if not user:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    if user.id == current_admin.id and not status_data.is_active:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account."
        )

    # PROTECT THE LAST ACTIVE ADMINISTRATOR

    if (
        user.role == UserRole.ADMINISTRATOR
        and user.is_active
        and not status_data.is_active
    ):

        active_admins = get_active_admin_count(db)

        if active_admins <= 1:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate the last active administrator."
            )

    if user.is_active != status_data.is_active:
        # A status change also revokes tokens issued before it, so a
        # deactivated-then-reactivated user cannot reuse an old token.
        user.token_version = User.token_version + 1

    user.is_active = status_data.is_active

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError as exc:
        db.rollback()
        _raise_for_admin_integrity_error(exc, "Unable to update user status.")

    except SQLAlchemyError:
        db.rollback()
        logger.exception("User status update failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update user status."
        )

    return user
