"""Reusable FastAPI dependencies: DB session, current user and role guards."""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import Role
from app.models import User
from app.security import decode_access_token
from app.services.errors import AuthenticationError, ForbiddenError

bearer_scheme = HTTPBearer(auto_error=False, description="Jeton JWT obtenu via /api/auth/login")

__all__ = ["bearer_scheme", "get_current_user", "get_db", "require_role"]


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from the Bearer token, or raise 401."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Authentification requise.")
    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AuthenticationError("Jeton d'authentification invalide ou expiré.") from exc

    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("Compte introuvable ou jeton invalide.")
    return user


def require_role(*roles: Role) -> Callable[..., User]:
    """Dependency factory: allow only the given roles (403 otherwise)."""
    allowed = set(roles)

    def role_dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise ForbiddenError("Accès interdit pour votre rôle.")
        return current_user

    return role_dependency
