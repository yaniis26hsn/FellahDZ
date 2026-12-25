"""Authentication service: registration, credential check and token response."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.schemas import TokenOut, UserLogin, UserOut, UserRegister
from app.security import create_access_token, hash_password, verify_password
from app.services.errors import AuthenticationError, ConflictError

INVALID_CREDENTIALS_MESSAGE = "Email ou mot de passe incorrect."
DUPLICATE_EMAIL_MESSAGE = "Un compte existe déjà avec cet email."


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == _normalize_email(email)))


def register_user(db: Session, payload: UserRegister) -> User:
    """Create a new account; emails are unique (409 on duplicate)."""
    email = _normalize_email(str(payload.email))
    if find_user_by_email(db, email) is not None:
        raise ConflictError(DUPLICATE_EMAIL_MESSAGE)

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        farm_name=payload.farm_name if payload.role.value == "producteur" else None,
        role=payload.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:  # concurrent registration with the same email
        db.rollback()
        raise ConflictError(DUPLICATE_EMAIL_MESSAGE) from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: UserLogin) -> User:
    """Return the user when credentials match, otherwise raise 401."""
    user = find_user_by_email(db, str(payload.email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError(INVALID_CREDENTIALS_MESSAGE)
    return user


def build_token_response(user: User, expires_delta: timedelta | None = None) -> TokenOut:
    """Issue a JWT for the user and wrap it with the public profile."""
    settings = get_settings()
    lifetime = (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    token = create_access_token(user.id, user.role, expires_delta=lifetime)
    return TokenOut(
        access_token=token,
        token_type="bearer",
        expires_in=int(lifetime.total_seconds()),
        user=UserOut.model_validate(user),
    )
