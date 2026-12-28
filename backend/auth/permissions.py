
from fastapi import Depends, HTTPException, status

from backend.auth.dependencies import get_current_user
from backend.auth.models import User, UserRole


def require_roles(*allowed_roles: UserRole):
    """
    Restrict an endpoint to users with specified roles.
    """

    def role_checker(
        current_user: User = Depends(get_current_user)
    ):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource."
            )

        return current_user

    return role_checker


# Role permission definitions

ADMIN_ONLY = require_roles(
    UserRole.ADMINISTRATOR
)

# Roles allowed to upload documents. Shared with the upload middleware so
# the role is enforced before the request body is read.
UPLOAD_ROLES = (
    UserRole.ADMINISTRATOR,
    UserRole.GEOLOGIST
)

ADMIN_AND_GEOLOGIST = require_roles(*UPLOAD_ROLES)

ALL_AUTHENTICATED_USERS = require_roles(
    UserRole.ADMINISTRATOR,
    UserRole.GEOLOGIST,
    UserRole.RESEARCHER
)
