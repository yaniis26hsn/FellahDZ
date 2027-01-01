"""Sub-order routes: producer dashboard and state-machine transitions."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_role
from app.enums import Role, SubOrderStatus
from app.models import User
from app.schemas import SubOrderListOut, SubOrderOut, SubOrderStatusUpdate
from app.services import suborders as suborder_service

router = APIRouter(prefix="/api/suborders", tags=["sous-commandes"])

ProducerUser = Annotated[User, Depends(require_role(Role.PRODUCTEUR))]
SubOrderId = Annotated[int, Path(ge=1, description="Identifiant de la sous-commande")]
LimitQuery = Annotated[int, Query(ge=1, le=100, description="Nombre maximum d'éléments")]
OffsetQuery = Annotated[int, Query(ge=0, description="Décalage de pagination")]


@router.get("", response_model=SubOrderListOut, summary="Sous-commandes du producteur connecté")
def list_sub_orders(
    producer: ProducerUser,
    db: Session = Depends(get_db),
    status: Annotated[SubOrderStatus | None, Query(description="Filtrer par statut")] = None,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> SubOrderListOut:
    return suborder_service.list_producer_sub_orders(
        db, producer, status=status, limit=limit, offset=offset
    )


@router.patch(
    "/{sub_order_id}/status",
    response_model=SubOrderOut,
    summary="Faire évoluer le statut d'une de ses sous-commandes",
)
def update_sub_order_status(
    sub_order_id: SubOrderId,
    payload: SubOrderStatusUpdate,
    producer: ProducerUser,
    db: Session = Depends(get_db),
) -> SubOrderOut:
    return suborder_service.update_sub_order_status(db, producer, sub_order_id, payload.status)
