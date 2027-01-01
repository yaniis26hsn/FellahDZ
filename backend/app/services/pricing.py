"""Pure pricing rules: money/quantity rounding and dynamic anti-waste discount."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Protocol

MONEY_QUANTUM = Decimal("0.01")
QUANTITY_QUANTUM = Decimal("0.001")
ANTI_WASTE_DISCOUNT_PERCENT = 40
ANTI_WASTE_MULTIPLIER = Decimal("0.60")
ANTI_WASTE_DELAY = timedelta(hours=48)


class PriceableProduct(Protocol):
    price_per_unit: Decimal
    stock: Decimal
    waste_threshold: Decimal
    is_fresh: bool
    harvest_date: datetime | None


@dataclass(frozen=True)
class Pricing:
    """Computed price view of a product (never persisted on Product)."""

    unit_price: Decimal
    final_unit_price: Decimal
    discount_percent: int
    is_anti_waste: bool


@dataclass(frozen=True)
class LineTotals:
    """Monetary totals of one cart/order line."""

    subtotal: Decimal
    discount: Decimal
    total: Decimal


def as_decimal(value: Decimal | int | str) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def quantize_money(value: Decimal | int | str) -> Decimal:
    """Round a monetary amount to 2 decimals (ROUND_HALF_UP)."""
    return as_decimal(value).quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def quantize_quantity(value: Decimal | int | str) -> Decimal:
    """Round a stock/quantity/threshold to 3 decimals (ROUND_HALF_UP)."""
    return as_decimal(value).quantize(QUANTITY_QUANTUM, rounding=ROUND_HALF_UP)


def _naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def compute_pricing(product: PriceableProduct, now: datetime | None = None) -> Pricing:
    """Compute the dynamic anti-waste -40 % rule at read/checkout time.

    The discount applies only when the product is fresh, has a harvest date older
    than 48 hours (strict) and its stock is strictly above the waste threshold.
    """
    unit_price = quantize_money(product.price_per_unit)
    current = _naive_utc(now) if now is not None else datetime.now(UTC).replace(tzinfo=None)
    harvest = _naive_utc(product.harvest_date) if product.harvest_date is not None else None

    eligible = bool(
        product.is_fresh
        and harvest is not None
        and current - harvest > ANTI_WASTE_DELAY
        and product.stock > product.waste_threshold
    )
    if eligible:
        final_price = quantize_money(unit_price * ANTI_WASTE_MULTIPLIER)
        return Pricing(
            unit_price=unit_price,
            final_unit_price=final_price,
            discount_percent=ANTI_WASTE_DISCOUNT_PERCENT,
            is_anti_waste=True,
        )
    return Pricing(
        unit_price=unit_price,
        final_unit_price=unit_price,
        discount_percent=0,
        is_anti_waste=False,
    )


def compute_line_totals(
    unit_price: Decimal | int | str,
    final_unit_price: Decimal | int | str,
    quantity: Decimal | int | str,
) -> LineTotals:
    """Compute before-discount, discount and final totals for one line."""
    subtotal = quantize_money(as_decimal(unit_price) * as_decimal(quantity))
    total = quantize_money(as_decimal(final_unit_price) * as_decimal(quantity))
    return LineTotals(subtotal=subtotal, discount=subtotal - total, total=total)
