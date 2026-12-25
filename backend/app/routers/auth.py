"""Authentication routes: register, login and current profile."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import TokenOut, UserLogin, UserOut, UserRegister
from app.services import auth as auth_service

router = APIRouter(prefix="/api/auth", tags=["authentification"])


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte (client ou producteur) et obtenir un JWT",
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> TokenOut:
    user = auth_service.register_user(db, payload)
    return auth_service.build_token_response(user)


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Se connecter et obtenir un JWT",
)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenOut:
    user = auth_service.authenticate_user(db, payload)
    return auth_service.build_token_response(user)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Profil de l'utilisateur connecté",
)
def read_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)
