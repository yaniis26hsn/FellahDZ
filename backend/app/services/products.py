"""Product service: pure quantity/price rules, public catalog and ownership checks."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.enums import Category, UnitType
from app.models import Product, User, utcnow
from app.schemas import ProductCreate, ProductOut, ProductUpdate
from app.services.errors import BusinessValidationError, NotFoundError
from app.services.pricing import Pricing, compute_pricing
from app.services.seasonality import SeasonLookup, load_season_lookup

MONEY_QUANTUM = Decimal("0.01")
QUANTITY_QUANTUM = Decimal("0.001")
MAX_PRICE = Decimal("99999999.99")
MAX_QUANTITY = Decimal("9999999.999")
MAX_SEARCH_LENGTH = 120

PRODUCT_NOT_FOUND_MESSAGE = "Produit introuvable."
UNITE_INTEGER_MESSAGE = (
    "Pour un produit vendu à l'unité, le stock et le seuil anti-gaspi "
    "doivent être des nombres entiers."
)


# --------------------------------------------------------------------------- #
# Pure business rules (unit-tested without a database)
# --------------------------------------------------------------------------- #


def _as_decimal(value: Decimal | int | str) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def quantize_money(value: Decimal | int | str) -> Decimal:
    """Round a monetary amount to 2 decimals (ROUND_HALF_UP)."""
    return _as_decimal(value).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def quantize_quantity(value: Decimal | int | str) -> Decimal:
    """Round a stock/quantity/threshold to 3 decimals (ROUND_HALF_UP)."""
    return _as_decimal(value).quantize(QUANTITY_QUANTUM, rounding=ROUND_HALF_UP)


def validate_product_price(price: Decimal | int | str) -> Decimal:
    """Prices must be strictly positive and fit the storage bound."""
    value = _as_decimal(price)
    if not value.is_finite() or value <= 0:
        raise BusinessValidationError("Le prix unitaire doit être strictement positif.")
    if value > MAX_PRICE:
        raise BusinessValidationError("Le prix unitaire est trop élevé.")
    return quantize_money(value)


def validate_product_quantities(
    unit_type: UnitType, stock: Decimal | int | str, waste_threshold: Decimal | int | str
) -> tuple[Decimal, Decimal]:
    """Validate stock and anti-waste threshold for the product's unit type.

    - both must be finite and >= 0;
    - ``unite`` products only accept whole numbers for stock and threshold;
    - ``poids`` products accept decimals (kg).
    """
    stock_value = _as_decimal(stock)
    threshold_value = _as_decimal(waste_threshold)
    if not stock_value.is_finite() or not threshold_value.is_finite():
        raise BusinessValidationError(
            "Le stock et le seuil anti-gaspi doivent être des nombres finis."
        )
    if stock_value < 0:
        raise BusinessValidationError("Le stock ne peut pas être négatif.")
    if threshold_value < 0:
        raise BusinessValidationError("Le seuil anti-gaspi ne peut pas être négatif.")
    if stock_value > MAX_QUANTITY or threshold_value > MAX_QUANTITY:
        raise BusinessValidationError("Le stock ou le seuil anti-gaspi est trop élevé.")
    if unit_type is UnitType.UNITE and (
        stock_value != stock_value.to_integral_value()
        or threshold_value != threshold_value.to_integral_value()
    ):
        raise BusinessValidationError(UNITE_INTEGER_MESSAGE)
    return quantize_quantity(stock_value), quantize_quantity(threshold_value)


def escape_like(term: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --------------------------------------------------------------------------- #
# Database operations
# --------------------------------------------------------------------------- #


def _get_owned_product(db: Session, producer: User, product_id: int) -> Product:
    statement = (
        select(Product)
        .options(joinedload(Product.producer))
        .where(Product.id == product_id, Product.producer_id == producer.id)
    )
    product = db.scalar(statement)
    if product is None:
        # Missing and not-owned products are indistinguishable (no resource leak).
        raise NotFoundError(PRODUCT_NOT_FOUND_MESSAGE)
    return product


def _reference_time(now: datetime | None = None) -> datetime:
    """Return a naive UTC reference time for pricing/seasonality calculations."""
    current = now or utcnow()
    if current.tzinfo is not None:
        return current.astimezone(UTC).replace(tzinfo=None)
    return current


def build_product_out(
    product: Product,
    *,
    now: datetime | None = None,
    season_lookup: SeasonLookup | None = None,
    pricing: Pricing | None = None,
) -> ProductOut:
    """Serialize a product with dynamically computed anti-waste and season fields."""
    reference = _reference_time(now)
    computed_pricing = pricing or compute_pricing(product, reference)
    is_seasonal = (
        season_lookup.is_in_season(product.name, reference.month)
        if season_lookup is not None
        else False
    )
    return ProductOut(
        id=product.id,
        producer_id=product.producer_id,
        producer_name=product.producer_name,
        farm_name=product.farm_name,
        name=product.name,
        description=product.description,
        category=product.category,
        unit_type=product.unit_type,
        price_per_unit=computed_pricing.unit_price,
        discount_percent=computed_pricing.discount_percent,
        final_unit_price=computed_pricing.final_unit_price,
        is_anti_waste=computed_pricing.is_anti_waste,
        is_seasonal=is_seasonal,
        stock=product.stock,
        is_fresh=product.is_fresh,
        harvest_date=product.harvest_date,
        waste_threshold=product.waste_threshold,
        is_active=product.is_active,
        created_at=product.created_at,
    )


def list_public_products(
    db: Session,
    *,
    q: str | None = None,
    category: Category | None = None,
    producer_id: int | None = None,
    season: bool = False,
    now: datetime | None = None,
    season_lookup: SeasonLookup | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Product], int]:
    """Active products for the public catalog, with search/category/producer/season filters."""
    conditions = [Product.is_active.is_(True)]
    if category is not None:
        conditions.append(Product.category == category)
    if producer_id is not None:
        conditions.append(Product.producer_id == producer_id)
    if q is not None:
        term = q.strip().lower()[:MAX_SEARCH_LENGTH]
        if term:
            pattern = f"%{escape_like(term)}%"
            conditions.append(
                or_(
                    func.lower(Product.name).like(pattern, escape="\\"),
                    func.lower(func.coalesce(Product.description, "")).like(pattern, escape="\\"),
                )
            )

    statement = (
        select(Product)
        .options(joinedload(Product.producer))
        .where(*conditions)
        .order_by(Product.created_at.desc(), Product.id.desc())
    )

    if season:
        # Season matching uses the shared NFKD normalization, so filtering is done
        # in Python after loading the small seasonal calendar once (no N+1).
        lookup = season_lookup or load_season_lookup(db)
        month = _reference_time(now).month
        matching = [
            product
            for product in db.scalars(statement).all()
            if lookup.is_in_season(product.name, month)
        ]
        return matching[offset : offset + limit], len(matching)

    total = db.scalar(select(func.count(Product.id)).where(*conditions)) or 0
    items = list(db.scalars(statement.limit(limit).offset(offset)).all())
    return items, int(total)


def get_public_product(db: Session, product_id: int) -> Product:
    """Return one active product or raise 404."""
    statement = (
        select(Product)
        .options(joinedload(Product.producer))
        .where(Product.id == product_id, Product.is_active.is_(True))
    )
    product = db.scalar(statement)
    if product is None:
        raise NotFoundError(PRODUCT_NOT_FOUND_MESSAGE)
    return product


def list_producer_products(
    db: Session, producer: User, *, limit: int = 50, offset: int = 0
) -> tuple[list[Product], int]:
    """All products of the connected producer, including deactivated ones."""
    condition = Product.producer_id == producer.id
    total = db.scalar(select(func.count(Product.id)).where(condition)) or 0
    statement = (
        select(Product)
        .options(joinedload(Product.producer))
        .where(condition)
        .order_by(Product.created_at.desc(), Product.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(statement).all())
    return items, int(total)


def create_product(db: Session, producer: User, payload: ProductCreate) -> Product:
    """Create an active product owned by the connected producer."""
    price = validate_product_price(payload.price_per_unit)
    stock, threshold = validate_product_quantities(
        payload.unit_type, payload.stock, payload.waste_threshold
    )
    product = Product(
        producer_id=producer.id,
        name=payload.name,
        description=payload.description,
        category=payload.category,
        unit_type=payload.unit_type,
        price_per_unit=price,
        stock=stock,
        is_fresh=payload.is_fresh,
        harvest_date=payload.harvest_date,
        waste_threshold=threshold,
        is_active=True,
    )
    db.add(product)
    db.commit()
    return _get_owned_product(db, producer, product.id)


def update_product(db: Session, producer: User, product_id: int, payload: ProductUpdate) -> Product:
    """Patch an owned product; stock/unit invariants are checked on the merged state."""
    product = _get_owned_product(db, producer, product_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise BusinessValidationError("Aucune modification fournie.")

    # Validate the merged product state before mutating the ORM instance.
    new_unit_type: UnitType = updates.get("unit_type", product.unit_type)
    raw_stock = updates.get("stock", product.stock)
    raw_threshold = updates.get("waste_threshold", product.waste_threshold)
    if raw_stock is None or raw_threshold is None:
        raise BusinessValidationError("Le stock et le seuil anti-gaspi ne peuvent pas être nuls.")
    new_stock, new_threshold = validate_product_quantities(new_unit_type, raw_stock, raw_threshold)

    new_price: Decimal | None = None
    if "price_per_unit" in updates:
        raw_price = updates["price_per_unit"]
        if raw_price is None:
            raise BusinessValidationError("Le prix unitaire ne peut pas être nul.")
        new_price = validate_product_price(raw_price)

    required_updates = {
        "name": "Le nom du produit",
        "category": "La catégorie",
        "is_fresh": "Le champ « frais »",
        "is_active": "Le champ « actif »",
    }
    for field, label in required_updates.items():
        if field in updates and updates[field] is None:
            raise BusinessValidationError(f"{label} ne peut pas être nul.")

    # All invariants hold: apply the merged changes in one transaction.
    if "name" in updates:
        product.name = updates["name"]
    if "description" in updates:
        product.description = updates["description"]
    if "category" in updates:
        product.category = updates["category"]
    product.unit_type = new_unit_type
    product.stock = new_stock
    product.waste_threshold = new_threshold
    if "is_fresh" in updates:
        product.is_fresh = updates["is_fresh"]
    if "harvest_date" in updates:
        product.harvest_date = updates["harvest_date"]
    if "is_active" in updates:
        product.is_active = updates["is_active"]
    if new_price is not None:
        product.price_per_unit = new_price
    product.updated_at = utcnow()

    db.commit()
    return _get_owned_product(db, producer, product_id)


def deactivate_product(db: Session, producer: User, product_id: int) -> None:
    """Soft-delete an owned product (idempotent)."""
    product = _get_owned_product(db, producer, product_id)
    if product.is_active:
        product.is_active = False
        product.updated_at = utcnow()
        db.commit()
