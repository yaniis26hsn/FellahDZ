from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_role
from app.models import Role, User
from app.schemas import CartItemAdd, CartItemUpdate, CartOut
from app.services import cart as cart_service
from app.services.serializers import build_cart_out

router = APIRouter(prefix="/cart", tags=["Panier"])


@router.get("", response_model=CartOut)
def read_cart(
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = cart_service.get_cart(db, current_user.id)
    return build_cart_out(db, cart)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_201_CREATED)
def add_cart_item(
    payload: CartItemAdd,
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = cart_service.add_item(db, current_user, payload.product_id, payload.quantity)
    return build_cart_out(db, cart)


@router.patch("/items/{item_id}", response_model=CartOut)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdate,
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = cart_service.update_item(db, current_user, item_id, payload.quantity)
    return build_cart_out(db, cart)


@router.delete("/items/{item_id}", response_model=CartOut)
def remove_cart_item(
    item_id: int,
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> CartOut:
    cart = cart_service.remove_item(db, current_user, item_id)
    return build_cart_out(db, cart)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_cart(
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> Response:
    cart_service.clear_cart(db, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
