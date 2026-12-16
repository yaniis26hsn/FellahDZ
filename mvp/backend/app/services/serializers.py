"""Transformation des modèles ORM en schémas de réponse (avec règles dynamiques)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    Cart,
    CartItem,
    Order,
    OrderStatus,
    Product,
    SeasonalCalendar,
    SubOrder,
    SubOrderItem,
    SubOrderStatus,
    utcnow,
)
from app.schemas import (
    CartLineOut,
    CartOut,
    CartProducerGroupOut,
    OrderItemOut,
    OrderOut,
    ProductOut,
    SubOrderOut,
)
from app.services.order_state import next_statuses
from app.services.pricing import compute_pricing, line_total, money
from app.services.seasonality import (
    is_in_season,
    months_from_str,
    normalize_name,
)


def _season_info(
    product_name: str, season_map: dict[str, SeasonalCalendar], month: int
) -> tuple[bool, list[int]]:
    entry = season_map.get(normalize_name(product_name))
    if entry is None:
        return False, []
    months = months_from_str(entry.months)
    return is_in_season(months, month), months


def product_to_out(
    product: Product,
    season_map: dict[str, SeasonalCalendar],
    now: datetime | None = None,
) -> ProductOut:
    now = now or utcnow()
    pricing = compute_pricing(product, now)
    in_season, season_months = _season_info(product.name, season_map, now.month)
    producer = product.producer
    return ProductOut(
        id=product.id,
        producer_id=product.producer_id,
        producer_name=producer.full_name if producer else "",
        farm_name=producer.farm_name if producer else None,
        name=product.name,
        description=product.description,
        category=product.category,
        unit_type=product.unit_type,
        price_per_unit=pricing.unit_price,
        final_price=pricing.final_price,
        discount_percent=pricing.discount_percent,
        is_anti_waste=pricing.is_anti_waste,
        is_in_season=in_season,
        season_months=season_months,
        stock=product.stock,
        is_fresh=product.is_fresh,
        harvest_date=product.harvest_date,
        waste_threshold=product.waste_threshold,
        is_active=product.is_active,
        created_at=product.created_at,
    )


def load_cart_items(db: Session, cart_id: int) -> list[CartItem]:
    stmt = (
        select(CartItem)
        .where(CartItem.cart_id == cart_id)
        .options(joinedload(CartItem.product).joinedload(Product.producer))
        .order_by(CartItem.id)
    )
    return list(db.scalars(stmt).unique().all())


def build_cart_out(
    db: Session,
    cart: Cart | None,
    now: datetime | None = None,
) -> CartOut:
    now = now or utcnow()
    empty = CartOut(
        id=cart.id if cart else None,
        item_count=0,
        subtotal=money(0),
        discount_total=money(0),
        total=money(0),
        groups=[],
    )
    if cart is None:
        return empty

    items = load_cart_items(db, cart.id)
    if not items:
        return empty

    groups: dict[int, dict] = {}
    item_count = 0
    grand_subtotal = money(0)
    grand_total = money(0)

    for item in items:
        product = item.product
        if product is None:
            continue
        pricing = compute_pricing(product, now)
        total_line = line_total(item.quantity, pricing.final_price)
        producer = product.producer
        group = groups.setdefault(
            product.producer_id,
            {
                "producer_name": producer.full_name if producer else "",
                "farm_name": producer.farm_name if producer else None,
                "lines": [],
                "subtotal": money(0),
                "total": money(0),
            },
        )
        unit_qty = Decimal(str(item.quantity))
        group["lines"].append(
            CartLineOut(
                item_id=item.id,
                product_id=product.id,
                product_name=product.name,
                producer_id=product.producer_id,
                producer_name=producer.full_name if producer else "",
                farm_name=producer.farm_name if producer else None,
                category=product.category,
                unit_type=product.unit_type,
                quantity=item.quantity,
                unit_price=pricing.unit_price,
                final_unit_price=pricing.final_price,
                discount_percent=pricing.discount_percent,
                line_total=total_line,
                is_anti_waste=pricing.is_anti_waste,
                stock=product.stock,
                is_active=product.is_active,
            )
        )
        group["subtotal"] += money(unit_qty * pricing.unit_price)
        group["total"] += total_line
        grand_subtotal += money(unit_qty * pricing.unit_price)
        grand_total += total_line
        item_count += 1

    producer_groups: list[CartProducerGroupOut] = []
    for producer_id, group in groups.items():
        subtotal = money(group["subtotal"])
        total = money(group["total"])
        producer_groups.append(
            CartProducerGroupOut(
                producer_id=producer_id,
                producer_name=group["producer_name"],
                farm_name=group["farm_name"],
                lines=group["lines"],
                subtotal=subtotal,
                discount_total=money(subtotal - total),
                total=total,
            )
        )

    grand_subtotal = money(grand_subtotal)
    grand_total = money(grand_total)
    return CartOut(
        id=cart.id,
        item_count=item_count,
        subtotal=grand_subtotal,
        discount_total=money(grand_subtotal - grand_total),
        total=grand_total,
        groups=producer_groups,
    )


def sub_order_item_to_out(item: SubOrderItem) -> OrderItemOut:
    return OrderItemOut(
        product_id=item.product_id,
        product_name=item.product_name,
        unit_type=item.unit_type,
        quantity=item.quantity,
        unit_price=item.unit_price,
        discount_percent=item.discount_percent,
        final_unit_price=item.final_unit_price,
        line_total=item.line_total,
    )


def sub_order_to_out(sub_order: SubOrder) -> SubOrderOut:
    producer = sub_order.producer
    order = sub_order.order
    client_name = order.client.full_name if order and order.client else None
    return SubOrderOut(
        id=sub_order.id,
        order_id=sub_order.order_id,
        order_reference=order.reference if order else "",
        producer_id=sub_order.producer_id,
        producer_name=producer.full_name if producer else "",
        farm_name=producer.farm_name if producer else None,
        client_name=client_name,
        status=SubOrderStatus(sub_order.status),
        next_statuses=next_statuses(sub_order.status),
        subtotal=sub_order.subtotal,
        total_discount=sub_order.total_discount,
        total=sub_order.total,
        items=[sub_order_item_to_out(item) for item in sub_order.items],
        created_at=sub_order.created_at,
        updated_at=sub_order.updated_at,
    )


def derive_order_status(sub_orders: list[SubOrder]) -> OrderStatus:
    statuses = [SubOrderStatus(sub.status) for sub in sub_orders]
    if not statuses:
        return OrderStatus.EN_ATTENTE
    if all(s == SubOrderStatus.REFUSEE for s in statuses):
        return OrderStatus.REFUSEE
    if all(s == SubOrderStatus.LIVREE for s in statuses):
        return OrderStatus.LIVREE
    if all(s == SubOrderStatus.EN_ATTENTE for s in statuses):
        return OrderStatus.EN_ATTENTE
    return OrderStatus.EN_COURS


def order_to_out(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        reference=order.reference,
        client_id=order.client_id,
        client_name=order.client.full_name if order.client else "",
        status=derive_order_status(order.sub_orders),
        subtotal=money(Decimal(str(order.total_amount)) + Decimal(str(order.total_discount))),
        total_discount=order.total_discount,
        total_amount=order.total_amount,
        created_at=order.created_at,
        sub_orders=[sub_order_to_out(sub) for sub in order.sub_orders],
    )


def order_load_options():
    return (
        joinedload(Order.client),
        selectinload(Order.sub_orders).joinedload(SubOrder.producer),
        selectinload(Order.sub_orders).selectinload(SubOrder.items),
    )


def sub_order_load_options():
    return (
        joinedload(SubOrder.producer),
        joinedload(SubOrder.order).joinedload(Order.client),
        selectinload(SubOrder.items),
    )
