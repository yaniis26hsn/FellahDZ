"""Pure quantity typing rules (unite = whole number, poids = decimal kg)."""

from decimal import Decimal

from app.enums import UnitType
from app.services.errors import BusinessValidationError
from app.services.pricing import as_decimal, quantize_quantity

MAX_QUANTITY = Decimal("9999999.999")


def validate_quantity(unit_type: UnitType, quantity: Decimal | int | str) -> Decimal:
    """Validate a cart/order quantity against the product's unit type."""
    value = as_decimal(quantity)
    if not value.is_finite():
        raise BusinessValidationError("La quantité doit être un nombre fini.")
    if value <= 0:
        raise BusinessValidationError("La quantité doit être strictement positive.")
    if value > MAX_QUANTITY:
        raise BusinessValidationError("La quantité est trop élevée.")
    if value != quantize_quantity(value):
        raise BusinessValidationError("La quantité doit comporter au plus 3 décimales.")
    if unit_type is UnitType.UNITE and value != value.to_integral_value():
        raise BusinessValidationError(
            "Pour un produit vendu à l'unité, la quantité doit être un nombre entier."
        )
    return quantize_quantity(value)
