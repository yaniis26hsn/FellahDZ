"""Règles tarifaires : remise anti-gaspi dynamique et validation des quantités."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.models import Product, UnitType, utcnow

ANTI_WASTE_DISCOUNT_PERCENT = 40
ANTI_WASTE_MIN_AGE_HOURS = 48
TWO_PLACES = Decimal("0.01")
THREE_PLACES = Decimal("0.001")


@dataclass(frozen=True)
class Pricing:
    unit_price: Decimal
    final_price: Decimal
    discount_percent: int
    is_anti_waste: bool


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def compute_pricing(product: Product, now: datetime | None = None) -> Pricing:
    """Calcule le prix courant d'un produit.

    Règle anti-gaspi : un produit frais dont la récolte date de plus de 48 h
    et dont le stock est strictement supérieur au seuil défini bénéficie
    automatiquement d'une remise de 40 %, calculée à la volée (sans cron).
    """
    now = now or utcnow()
    unit_price = money(product.price_per_unit)

    is_old_fresh = (
        product.is_fresh
        and product.harvest_date is not None
        and now - product.harvest_date > timedelta(hours=ANTI_WASTE_MIN_AGE_HOURS)
    )
    above_threshold = Decimal(str(product.stock)) > Decimal(str(product.waste_threshold))

    if is_old_fresh and above_threshold:
        factor = (Decimal(100) - ANTI_WASTE_DISCOUNT_PERCENT) / Decimal(100)
        return Pricing(
            unit_price=unit_price,
            final_price=money(unit_price * factor),
            discount_percent=ANTI_WASTE_DISCOUNT_PERCENT,
            is_anti_waste=True,
        )

    return Pricing(
        unit_price=unit_price,
        final_price=unit_price,
        discount_percent=0,
        is_anti_waste=False,
    )


def line_total(quantity, final_price) -> Decimal:
    return money(Decimal(str(quantity)) * Decimal(str(final_price)))


class QuantityError(ValueError):
    """Quantité invalide au regard de la typologie unité / poids."""


def validate_quantity(unit_type: str, quantity) -> Decimal:
    q = Decimal(str(quantity))
    if q <= 0:
        raise QuantityError("La quantité doit être strictement positive.")

    if unit_type == UnitType.UNITE.value:
        if q != q.to_integral_value():
            raise QuantityError(
                "Ce produit se vend à l'unité : la quantité doit être un nombre entier."
            )
        return q.quantize(Decimal("1"))

    q3 = q.quantize(THREE_PLACES, rounding=ROUND_HALF_UP)
    if q != q3:
        raise QuantityError("Ce produit se vend au poids : 3 décimales maximum (ex. 1.5 kg).")
    return q3
