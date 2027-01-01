"""Producer sub-order service: scoped listing and state-machine transitions."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.enums import SubOrderStatus
from app.models import Order, SubOrder, User
from app.schemas import SubOrderListOut, SubOrderOut
from app.services.errors import NotFoundError
from app.services.orders import serialize_sub_order

SUBORDER_NOT_FOUND_MESSAGE = "Sous-commande introuvable."


def _sub_order_query():
    return select(SubOrder).options(
        joinedload(SubOrder.order).joinedload(Order.client),
        joinedload(SubOrder.producer),
        selectinload(SubOrder.items),
    )


def _get_owned_sub_order(db: Session, producer: User, sub_order_id: int) -> SubOrder:
    statement = _sub_order_query().where(
        SubOrder.id == sub_order_id, SubOrder.producer_id == producer.id
    )
    sub_order = db.scalar(statement)
    if sub_order is None:
        # Missing and another producer's sub-order are indistinguishable (no leak).
        raise NotFoundError(SUBORDER_NOT_FOUND_MESSAGE)
    return sub_order


def list_producer_sub_orders(
    db: Session,
    producer: User,
    *,
    status: SubOrderStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> SubOrderListOut:
    """List the connected producer's sub-orders, most recent first."""
    conditions = [SubOrder.producer_id == producer.id]
    if status is not None:
        conditions.append(SubOrder.status == status)
    total = db.scalar(select(func.count(SubOrder.id)).where(*conditions)) or 0
    statement = (
        _sub_order_query()
        .where(*conditions)
        .order_by(SubOrder.created_at.desc(), SubOrder.id.desc())
        .limit(limit)
        .offset(offset)
    )
    sub_orders = list(db.scalars(statement).all())
    return SubOrderListOut(
        items=[serialize_sub_order(sub_order) for sub_order in sub_orders],
        total=int(total),
        limit=limit,
        offset=offset,
    )


def update_sub_order_status(
    db: Session, producer: User, sub_order_id: int, target: SubOrderStatus
) -> SubOrderOut:
    """Apply an allowed state transition on a producer-owned sub-order (409 otherwise)."""
    try:
        sub_order = _get_owned_sub_order(db, producer, sub_order_id)
        sub_order.apply_transition(target)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return serialize_sub_order(sub_order)
