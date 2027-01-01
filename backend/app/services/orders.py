"""Order service: atomic multi-producer checkout, snapshots and client listings."""

from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.enums import SubOrderStatus
from app.models import Cart, Order, Product, SubOrder, SubOrderItem, User, utcnow
from app.schemas import (
    OrderListOut,
    OrderOut,
    SubOrderItemOut,
    SubOrderOut,
)
from app.services.errors import BusinessValidationError, ConflictError, NotFoundError
from app.services.pricing import (
    LineTotals,
    Pricing,
    compute_line_totals,
    compute_pricing,
    quantize_money,
    quantize_quantity,
)
from app.services.quantity import validate_quantity

ZERO = Decimal("0.00")
ORDER_NOT_FOUND_MESSAGE = "Commande introuvable."
OrderLine = tuple[Product, Decimal, Pricing, LineTotals]


def serialize_sub_order(sub_order: SubOrder) -> SubOrderOut:
    """Serialize a sub-order with its order, client, producer and item snapshots loaded."""
    order = sub_order.order
    return SubOrderOut(
        id=sub_order.id,
        order_id=sub_order.order_id,
        order_reference=order.reference,
        client_id=order.client_id,
        client_name=order.client.full_name,
        producer_id=sub_order.producer_id,
        producer_name=sub_order.producer.full_name,
        farm_name=sub_order.producer.farm_name,
        status=sub_order.status,
        subtotal=sub_order.subtotal,
        total_discount=sub_order.total_discount,
        total=sub_order.total,
        created_at=sub_order.created_at,
        updated_at=sub_order.updated_at,
        items=[
            SubOrderItemOut(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product_name,
                unit_type=item.unit_type,
                quantity=item.quantity,
                unit_price=item.unit_price,
                discount_percent=item.discount_percent,
                final_unit_price=item.final_unit_price,
                line_total=item.line_total,
            )
            for item in sub_order.items
        ],
    )


def serialize_order(order: Order) -> OrderOut:
    """Serialize a parent order with derived status and all sub-orders."""
    return OrderOut(
        id=order.id,
        reference=order.reference,
        client_id=order.client_id,
        status=order.derive_status(),
        total_amount=order.total_amount,
        total_discount=order.total_discount,
        created_at=order.created_at,
        sub_orders=[serialize_sub_order(sub_order) for sub_order in order.sub_orders],
    )


def _order_query():
    return select(Order).options(
        joinedload(Order.client),
        selectinload(Order.sub_orders).joinedload(SubOrder.producer),
        selectinload(Order.sub_orders).selectinload(SubOrder.items),
    )


def get_client_order(db: Session, client: User, order_id: int) -> OrderOut:
    """Return an order owned by the client (another client's order is a 404)."""
    statement = _order_query().where(Order.id == order_id, Order.client_id == client.id)
    order = db.scalar(statement)
    if order is None:
        raise NotFoundError(ORDER_NOT_FOUND_MESSAGE)
    return serialize_order(order)


def list_client_orders(
    db: Session, client: User, *, limit: int = 50, offset: int = 0
) -> OrderListOut:
    """List the connected client's orders, most recent first."""
    condition = Order.client_id == client.id
    total = db.scalar(select(func.count(Order.id)).where(condition)) or 0
    statement = (
        _order_query()
        .where(condition)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
        .offset(offset)
    )
    orders = list(db.scalars(statement).unique().all())
    return OrderListOut(
        items=[serialize_order(order) for order in orders],
        total=int(total),
        limit=limit,
        offset=offset,
    )


def _checkout(db: Session, client: User) -> int:
    """Create order/sub-orders in the current transaction and return the order id."""
    cart = db.scalar(
        select(Cart).options(selectinload(Cart.items)).where(Cart.client_id == client.id)
    )
    if cart is None or not cart.items:
        raise BusinessValidationError("Votre panier est vide.")

    product_ids = [item.product_id for item in cart.items]
    product_statement = select(Product).where(Product.id.in_(product_ids)).order_by(Product.id)
    if db.get_bind().dialect.name == "postgresql":
        product_statement = product_statement.with_for_update(of=Product)
    products = {product.id: product for product in db.scalars(product_statement).all()}

    now = utcnow()
    lines: list[OrderLine] = []
    for item in cart.items:
        product = products.get(item.product_id)
        if product is None:
            raise BusinessValidationError("Un produit de votre panier n'est plus disponible.")
        if not product.is_active:
            raise BusinessValidationError(f"Le produit « {product.name} » n'est plus disponible.")
        quantity = validate_quantity(product.unit_type, item.quantity)
        if quantity > product.stock:
            available = format(quantize_quantity(product.stock), "f")
            raise ConflictError(
                f"Stock insuffisant pour « {product.name} » (disponible : {available})."
            )
        pricing = compute_pricing(product, now)
        totals = compute_line_totals(pricing.unit_price, pricing.final_unit_price, quantity)
        lines.append((product, quantity, pricing, totals))

    groups: dict[int, list[OrderLine]] = {}
    for line in lines:
        product = line[0]
        groups.setdefault(product.producer_id, []).append(line)

    total_amount = quantize_money(sum((line[3].total for line in lines), ZERO))
    total_discount = quantize_money(sum((line[3].discount for line in lines), ZERO))

    order = Order(
        reference=f"TMP-{uuid4().hex[:24]}",
        client_id=client.id,
        total_amount=total_amount,
        total_discount=total_discount,
        created_at=now,
    )
    db.add(order)
    db.flush()
    order.reference = f"CMD-{order.id:06d}"

    for producer_id, producer_lines in groups.items():
        subtotal = quantize_money(sum((line[3].subtotal for line in producer_lines), ZERO))
        sub_discount = quantize_money(sum((line[3].discount for line in producer_lines), ZERO))
        sub_total = quantize_money(sum((line[3].total for line in producer_lines), ZERO))
        sub_order = SubOrder(
            order_id=order.id,
            producer_id=producer_id,
            status=SubOrderStatus.EN_ATTENTE,
            subtotal=subtotal,
            total_discount=sub_discount,
            total=sub_total,
            created_at=now,
            updated_at=now,
        )
        db.add(sub_order)
        db.flush()

        for product, quantity, pricing, totals in producer_lines:
            db.add(
                SubOrderItem(
                    sub_order_id=sub_order.id,
                    product_id=product.id,
                    product_name=product.name,
                    unit_type=product.unit_type,
                    quantity=quantity,
                    unit_price=pricing.unit_price,
                    discount_percent=pricing.discount_percent,
                    final_unit_price=pricing.final_unit_price,
                    line_total=totals.total,
                )
            )
            product.stock = quantize_quantity(product.stock - quantity)
            product.updated_at = now

    for item in list(cart.items):
        db.delete(item)
    db.flush()
    return order.id


def checkout(db: Session, client: User) -> OrderOut:
    """Validate the client's cart and atomically create 1 order + N sub-orders."""
    try:
        order_id = _checkout(db, client)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.expire_all()
    return get_client_order(db, client, order_id)
