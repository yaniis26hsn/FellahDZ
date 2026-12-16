"""Validation du panier et éclatement en commande parente / sous-commandes."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Cart,
    CartItem,
    Order,
    Product,
    SubOrder,
    SubOrderItem,
    SubOrderStatus,
    User,
    utcnow,
)
from app.schemas import OrderOut, SubOrderOut
from app.services.errors import (
    BusinessValidationError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.services.order_state import apply_transition
from app.services.pricing import (
    QuantityError,
    compute_pricing,
    line_total,
    money,
    validate_quantity,
)
from app.services.serializers import (
    order_load_options,
    order_to_out,
    sub_order_load_options,
    sub_order_to_out,
)


def checkout(db: Session, client: User) -> OrderOut:
    """Transforme le panier en 1 commande globale + N sous-commandes (1 par producteur)."""
    cart = db.scalar(select(Cart).where(Cart.client_id == client.id))
    if cart is None:
        raise BusinessValidationError("Votre panier est vide.")

    items = list(
        db.scalars(select(CartItem).where(CartItem.cart_id == cart.id).order_by(CartItem.id)).all()
    )
    if not items:
        raise BusinessValidationError("Votre panier est vide.")

    product_ids = [item.product_id for item in items]

    stmt = (
        select(Product)
        .where(Product.id.in_(product_ids))
        .options(joinedload(Product.producer))
        .with_for_update()
    )
    products = {p.id: p for p in db.scalars(stmt).unique().all()}

    now = utcnow()
    prepared = []
    for item in items:
        product = products.get(item.product_id)
        if product is None or not product.is_active:
            name = product.name if product else "Produit"
            raise ConflictError(f"« {name} » n'est plus disponible. Retirez-le de votre panier.")
        try:
            qty = validate_quantity(product.unit_type, item.quantity)
        except QuantityError as exc:
            raise BusinessValidationError(str(exc)) from exc
        stock = Decimal(str(product.stock))
        if qty > stock:
            raise ConflictError(
                f"Stock insuffisant pour « {product.name} » (disponible : {stock})."
            )
        pricing = compute_pricing(product, now)
        prepared.append((product, qty, pricing))

    order = Order(
        reference="PENDING",
        client_id=client.id,
        total_amount=money(0),
        total_discount=money(0),
        created_at=now,
    )
    db.add(order)
    db.flush()
    order.reference = f"CMD-{order.id:06d}"

    grouped: dict[int, list] = {}
    for product, qty, pricing in prepared:
        grouped.setdefault(product.producer_id, []).append((product, qty, pricing))

    grand_total = money(0)
    grand_discount = money(0)

    for producer_id, group in grouped.items():
        sub_order = SubOrder(
            order_id=order.id,
            producer_id=producer_id,
            status=SubOrderStatus.EN_ATTENTE.value,
            subtotal=money(0),
            total_discount=money(0),
            total=money(0),
            created_at=now,
            updated_at=now,
        )
        db.add(sub_order)
        db.flush()

        subtotal = money(0)
        total = money(0)
        for product, qty, pricing in group:
            base_line = line_total(qty, pricing.unit_price)
            final_line = line_total(qty, pricing.final_price)
            subtotal += base_line
            total += final_line
            db.add(
                SubOrderItem(
                    sub_order_id=sub_order.id,
                    product_id=product.id,
                    product_name=product.name,
                    unit_type=product.unit_type,
                    quantity=qty,
                    unit_price=pricing.unit_price,
                    discount_percent=pricing.discount_percent,
                    final_unit_price=pricing.final_price,
                    line_total=final_line,
                )
            )
            product.stock = (Decimal(str(product.stock)) - qty).quantize(Decimal("0.001"))

        sub_order.subtotal = money(subtotal)
        sub_order.total = money(total)
        sub_order.total_discount = money(subtotal - total)
        grand_total += money(total)
        grand_discount += money(subtotal - total)

    order.total_amount = money(grand_total)
    order.total_discount = money(grand_discount)

    for item in items:
        db.delete(item)

    db.commit()
    return get_order_for_user(db, client, order.id)


def get_order_for_user(db: Session, user: User, order_id: int) -> OrderOut:
    stmt = select(Order).where(Order.id == order_id).options(*order_load_options())
    order = db.scalar(stmt)
    if order is None:
        raise NotFoundError("Commande introuvable.")
    is_owner = order.client_id == user.id
    is_involved_producer = any(sub.producer_id == user.id for sub in order.sub_orders)
    if not (is_owner or is_involved_producer):
        raise ForbiddenError("Vous n'avez pas accès à cette commande.")
    return order_to_out(order)


def list_orders_for_client(db: Session, client: User) -> list[OrderOut]:
    stmt = (
        select(Order)
        .where(Order.client_id == client.id)
        .options(*order_load_options())
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    return [order_to_out(order) for order in db.scalars(stmt).unique().all()]


def list_sub_orders_for_producer(db: Session, producer: User) -> list[SubOrderOut]:
    stmt = (
        select(SubOrder)
        .where(SubOrder.producer_id == producer.id)
        .options(*sub_order_load_options())
        .order_by(SubOrder.created_at.desc(), SubOrder.id.desc())
    )
    return [sub_order_to_out(sub) for sub in db.scalars(stmt).unique().all()]


def update_sub_order_status(
    db: Session, producer: User, sub_order_id: int, target_status: SubOrderStatus
) -> SubOrderOut:
    stmt = select(SubOrder).where(SubOrder.id == sub_order_id).options(*sub_order_load_options())
    sub_order = db.scalar(stmt)
    if sub_order is None:
        raise NotFoundError("Sous-commande introuvable.")
    if sub_order.producer_id != producer.id:
        raise ForbiddenError("Cette sous-commande ne vous appartient pas.")
    apply_transition(sub_order, target_status)
    db.commit()
    db.refresh(sub_order)
    reloaded = db.scalar(
        select(SubOrder).where(SubOrder.id == sub_order_id).options(*sub_order_load_options())
    )
    return sub_order_to_out(reloaded)
