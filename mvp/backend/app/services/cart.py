"""Logique métier du panier unifié multi-producteurs."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Cart, CartItem, Product, User
from app.services.errors import BusinessValidationError, ConflictError, NotFoundError
from app.services.pricing import QuantityError, validate_quantity


def get_cart(db: Session, client_id: int) -> Cart | None:
    return db.scalar(select(Cart).where(Cart.client_id == client_id))


def get_or_create_cart(db: Session, client_id: int) -> Cart:
    cart = get_cart(db, client_id)
    if cart is None:
        cart = Cart(client_id=client_id)
        db.add(cart)
        db.flush()
    return cart


def _checked_quantity(product: Product, quantity) -> Decimal:
    try:
        return validate_quantity(product.unit_type, quantity)
    except QuantityError as exc:
        raise BusinessValidationError(str(exc)) from exc


def _ensure_stock(product: Product, requested_quantity: Decimal) -> None:
    stock = Decimal(str(product.stock))
    if requested_quantity > stock:
        unit_label = "kg" if product.unit_type == "poids" else "unité(s)"
        raise ConflictError(
            f"Stock insuffisant pour « {product.name} » (disponible : {stock} {unit_label})."
        )


def add_item(db: Session, client: User, product_id: int, quantity) -> Cart:
    product = db.scalar(
        select(Product).where(Product.id == product_id).options(joinedload(Product.producer))
    )
    if product is None:
        raise NotFoundError("Produit introuvable.")
    if not product.is_active:
        raise ConflictError("Ce produit n'est plus disponible.")

    qty = _checked_quantity(product, quantity)
    cart = get_or_create_cart(db, client.id)
    existing = db.scalar(
        select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == product.id)
    )
    new_quantity = qty + (Decimal(str(existing.quantity)) if existing else Decimal("0"))
    _ensure_stock(product, new_quantity)

    if existing is not None:
        existing.quantity = new_quantity
    else:
        db.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=qty))
    db.commit()
    return cart


def _get_owned_item(db: Session, client: User, item_id: int) -> CartItem:
    stmt = (
        select(CartItem)
        .join(Cart, Cart.id == CartItem.cart_id)
        .where(CartItem.id == item_id, Cart.client_id == client.id)
        .options(joinedload(CartItem.product), joinedload(CartItem.cart))
    )
    item = db.scalar(stmt)
    if item is None:
        raise NotFoundError("Ligne de panier introuvable.")
    return item


def update_item(db: Session, client: User, item_id: int, quantity) -> Cart:
    item = _get_owned_item(db, client, item_id)
    product = item.product
    if product is None or not product.is_active:
        raise ConflictError("Ce produit n'est plus disponible.")
    qty = _checked_quantity(product, quantity)
    _ensure_stock(product, qty)
    item.quantity = qty
    db.commit()
    return item.cart


def remove_item(db: Session, client: User, item_id: int) -> Cart:
    item = _get_owned_item(db, client, item_id)
    cart = item.cart
    db.delete(item)
    db.commit()
    return cart


def clear_cart(db: Session, client: User) -> None:
    cart = get_cart(db, client.id)
    if cart is None:
        return
    for item in list(cart.items):
        db.delete(item)
    db.commit()
