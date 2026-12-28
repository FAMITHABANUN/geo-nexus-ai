from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from backend.auth.models import UserRole
from backend.auth.security import MAX_EMAIL_LENGTH


def _clean_full_name(value: str) -> str:
    """Trim a display name and reject control characters."""

    cleaned = " ".join(value.split())

    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValueError("Full name contains invalid characters.")

    if len(cleaned) < 2:
        raise ValueError("Full name must contain at least 2 characters.")

    return cleaned


def _check_password(value: str) -> str:
    """Reject empty-looking passwords and NUL bytes."""

    if not value.strip():
        raise ValueError("Password must not be blank.")

    if "\x00" in value:
        raise ValueError("Password contains invalid characters.")

    return value


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr = Field(max_length=MAX_EMAIL_LENGTH)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        return _clean_full_name(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _check_password(value)

    @model_validator(mode="after")
    def password_must_not_equal_email(self):
        if self.password.strip().lower() == str(self.email).strip().lower():
            raise ValueError("Password must not be the same as the email.")

        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=20, max_length=8192)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    is_verified: bool


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserStatusUpdate(BaseModel):
    is_active: bool


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        return _clean_full_name(value)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(max_length=MAX_EMAIL_LENGTH)


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("token")
    @classmethod
    def validate_token(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Invalid reset token.")
        return value

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return _check_password(value)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return _check_password(value)
