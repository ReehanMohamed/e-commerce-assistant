"""FastAPI authentication and role-based access control dependencies."""

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from app.database.session import MongoSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.database.session import get_db
from app.models.user import User, UserRole
from app.security.auth import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: MongoSession = Depends(get_db),
) -> User:
    """Resolve the currently authenticated user from the Bearer JWT."""
    if not token:
        raise UnauthorizedError("Authentication token is missing")

    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise UnauthorizedError("Invalid authentication token") from exc

    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("User account not found")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the administrator role."""
    if current_user.role != UserRole.ADMIN.value:
        raise ForbiddenError("Administrator privileges are required")
    return current_user
