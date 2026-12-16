from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.deps import require_role
from app.models import Role, User
from app.schemas import OrderOut, SubOrderOut, SubOrderStatusUpdate
from app.services import orders as order_service

router = APIRouter(tags=["Commandes"])


@router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> OrderOut:
    """Valide le panier : 1 commande parente + 1 sous-commande indépendante par producteur."""
    return order_service.checkout(db, current_user)


@router.get("/orders", response_model=list[OrderOut])
def list_my_orders(
    current_user: User = Depends(require_role(Role.CLIENT)),
    db: Session = Depends(get_db),
) -> list[OrderOut]:
    return order_service.list_orders_for_client(db, current_user)


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    current_user: User = Depends(require_role(Role.CLIENT, Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> OrderOut:
    return order_service.get_order_for_user(db, current_user, order_id)


@router.get("/suborders", response_model=list[SubOrderOut])
def list_producer_suborders(
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> list[SubOrderOut]:
    return order_service.list_sub_orders_for_producer(db, current_user)


@router.patch("/suborders/{sub_order_id}/status", response_model=SubOrderOut)
def change_suborder_status(
    sub_order_id: int,
    payload: SubOrderStatusUpdate,
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> SubOrderOut:
    return order_service.update_sub_order_status(db, current_user, sub_order_id, payload.status)


@router.get("/health", tags=["Santé"])
def health_route() -> dict:
    return {
        "status": "ok",
        "service": get_settings().app_name,
        "timestamp": datetime.now(UTC).isoformat(),
    }
