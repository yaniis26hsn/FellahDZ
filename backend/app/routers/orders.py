"""Order routes: atomic checkout and client order history."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_role
from app.enums import Role
from app.models import User
from app.schemas import OrderListOut, OrderOut
from app.services import orders as order_service

router = APIRouter(prefix="/api/orders", tags=["commandes"])

ClientUser = Annotated[User, Depends(require_role(Role.CLIENT))]
OrderId = Annotated[int, Path(ge=1, description="Identifiant de la commande")]
LimitQuery = Annotated[int, Query(ge=1, le=100, description="Nombre maximum d'éléments")]
OffsetQuery = Annotated[int, Query(ge=0, description="Décalage de pagination")]


@router.post(
    "",
    response_model=OrderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Valider le panier : 1 commande parente + N sous-commandes producteurs",
)
def checkout(
    client: ClientUser,
    db: Session = Depends(get_db),
) -> OrderOut:
    return order_service.checkout(db, client)


@router.get("", response_model=OrderListOut, summary="Commandes du client connecté")
def list_orders(
    client: ClientUser,
    db: Session = Depends(get_db),
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> OrderListOut:
    return order_service.list_client_orders(db, client, limit=limit, offset=offset)


@router.get("/{order_id}", response_model=OrderOut, summary="Détail d'une de ses commandes")
def get_order(
    order_id: OrderId,
    client: ClientUser,
    db: Session = Depends(get_db),
) -> OrderOut:
    return order_service.get_client_order(db, client, order_id)
