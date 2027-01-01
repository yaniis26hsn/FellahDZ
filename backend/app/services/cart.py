"""Server-side cart service: one cart per client, quantities in unite/poids."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Cart, CartItem, Product, User, utcnow
from app.schemas import CartItemCreate, CartItemOut, CartItemUpdate, CartOut
from app.services.errors import BusinessValidationError, ConflictError, NotFoundError
from app.services.pricing import compute_line_totals, compute_pricing, quantize_quantity
from app.services.products import build_product_out
from app.services.quantity import validate_quantity
from app.services.seasonality import load_season_lookup

ZERO = Decimal("0.00")
PRODUCT_NOT_FOUND_MESSAGE = "Produit introuvable."
PRODUCT_UNAVAILABLE_MESSAGE = "Ce produit n'est plus disponible."
CART_ITEM_NOT_FOUND_MESSAGE = "Article de panier introuvable."


def _load_cart(db: Session, client: User) -> Cart | None:
    statement = (
        select(Cart)
        .options(selectinload(Cart.items).joinedload(CartItem.product).joinedload(Product.producer))
        .where(Cart.client_id == client.id)
    )
    return db.scalar(statement)


def _get_available_product(db: Session, product_id: int) -> Product:
    statement = (
        select(Product).options(joinedload(Product.producer)).where(Product.id == product_id)
    )
    product = db.scalar(statement)
    if product is None:
        raise NotFoundError(PRODUCT_NOT_FOUND_MESSAGE)
    if not product.is_active:
        raise BusinessValidationError(PRODUCT_UNAVAILABLE_MESSAGE)
    return product


def _ensure_stock(product: Product, quantity: Decimal) -> None:
    if quantity > product.stock:
        available = format(quantize_quantity(product.stock), "f")
        raise ConflictError(
            f"Stock insuffisant pour « {product.name} » (disponible : {available})."
        )


def build_cart_out(db: Session, cart: Cart | None) -> CartOut:
    """Build the cart response with dynamic pricing and line totals."""
    if cart is None:
        return CartOut(
            id=None,
            items=[],
            item_count=0,
            subtotal=ZERO,
            total_discount=ZERO,
            total=ZERO,
        )

    now = utcnow()
    season_lookup = load_season_lookup(db)
    lines: list[CartItemOut] = []
    subtotal = ZERO
    total_discount = ZERO
    total = ZERO

    for item in cart.items:
        product = item.product
        pricing = compute_pricing(product, now)
        line_totals = compute_line_totals(
            pricing.unit_price, pricing.final_unit_price, item.quantity
        )
        lines.append(
            CartItemOut(
                id=item.id,
                product=build_product_out(
                    product,
                    now=now,
                    season_lookup=season_lookup,
                    pricing=pricing,
                ),
                quantity=item.quantity,
                line_subtotal=line_totals.subtotal,
                line_discount=line_totals.discount,
                line_total=line_totals.total,
            )
        )
        subtotal += line_totals.subtotal
        total_discount += line_totals.discount
        total += line_totals.total

    return CartOut(
        id=cart.id,
        items=lines,
        item_count=len(lines),
        subtotal=subtotal,
        total_discount=total_discount,
        total=total,
    )


def get_cart(db: Session, client: User) -> CartOut:
    """Return the connected client's cart (empty cart when none exists)."""
    return build_cart_out(db, _load_cart(db, client))


def _reload_cart_out(db: Session, client: User) -> CartOut:
    db.expire_all()
    return build_cart_out(db, _load_cart(db, client))


def add_item(db: Session, client: User, payload: CartItemCreate) -> CartOut:
    """Add a quantity to the client's cart (merges with an existing line)."""
    product = _get_available_product(db, payload.product_id)
    quantity = validate_quantity(product.unit_type, payload.quantity)

    try:
        cart = _load_cart(db, client)
        if cart is None:
            cart = Cart(client_id=client.id)
            db.add(cart)
            db.flush()

        existing = next((item for item in cart.items if item.product_id == product.id), None)
        new_quantity = (existing.quantity if existing is not None else Decimal("0")) + quantity
        _ensure_stock(product, new_quantity)

        if existing is not None:
            existing.quantity = quantize_quantity(new_quantity)
        else:
            item = CartItem(product_id=product.id, quantity=quantize_quantity(quantity))
            cart.items.append(item)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _reload_cart_out(db, client)


def _get_owned_item(db: Session, client: User, item_id: int) -> CartItem:
    statement = (
        select(CartItem)
        .join(Cart, CartItem.cart_id == Cart.id)
        .where(CartItem.id == item_id, Cart.client_id == client.id)
    )
    item = db.scalar(statement)
    if item is None:
        raise NotFoundError(CART_ITEM_NOT_FOUND_MESSAGE)
    return item


def update_item(db: Session, client: User, item_id: int, payload: CartItemUpdate) -> CartOut:
    """Set an owned cart line quantity, validating unit type and stock."""
    try:
        item = _get_owned_item(db, client, item_id)
        product = _get_available_product(db, item.product_id)
        quantity = validate_quantity(product.unit_type, payload.quantity)
        _ensure_stock(product, quantity)
        item.quantity = quantity
        db.commit()
    except Exception:
        db.rollback()
        raise

    return _reload_cart_out(db, client)


def remove_item(db: Session, client: User, item_id: int) -> None:
    """Remove an owned cart line (404 for another client's or missing item)."""
    try:
        item = _get_owned_item(db, client, item_id)
        db.delete(item)
        db.commit()
    except Exception:
        db.rollback()
        raise
