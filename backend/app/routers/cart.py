"""Cart routes: one server-side cart per connected client."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_role
from app.enums import Role
from app.models import User
from app.schemas import CartItemCreate, CartItemUpdate, CartOut
from app.services import cart as cart_service

router = APIRouter(prefix="/api/cart", tags=["panier"])

ClientUser = Annotated[User, Depends(require_role(Role.CLIENT))]
CartItemId = Annotated[int, Path(ge=1, description="Identifiant de l'article du panier")]


@router.get("", response_model=CartOut, summary="Panier du client connecté")
def read_cart(
    client: ClientUser,
    db: Session = Depends(get_db),
) -> CartOut:
    return cart_service.get_cart(db, client)


@router.post(
    "/items",
    response_model=CartOut,
    status_code=status.HTTP_201_CREATED,
    summary="Ajouter un produit au panier (fusionne la quantité existante)",
)
def add_cart_item(
    payload: CartItemCreate,
    client: ClientUser,
    db: Session = Depends(get_db),
) -> CartOut:
    return cart_service.add_item(db, client, payload)


@router.patch(
    "/items/{item_id}",
    response_model=CartOut,
    summary="Modifier la quantité d'un article de son panier",
)
def update_cart_item(
    item_id: CartItemId,
    payload: CartItemUpdate,
    client: ClientUser,
    db: Session = Depends(get_db),
) -> CartOut:
    return cart_service.update_item(db, client, item_id, payload)


@router.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Retirer un article de son panier",
)
def remove_cart_item(
    item_id: CartItemId,
    client: ClientUser,
    db: Session = Depends(get_db),
) -> Response:
    cart_service.remove_item(db, client, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
