"""Unit tests for pure product business rules (no database)."""

from decimal import Decimal

import pytest

from app.enums import UnitType
from app.services.errors import BusinessValidationError
from app.services.products import (
    escape_like,
    quantize_money,
    quantize_quantity,
    validate_product_price,
    validate_product_quantities,
)


def test_quantize_money_rounds_half_up():
    assert quantize_money("10.005") == Decimal("10.01")
    assert quantize_money("10.004") == Decimal("10.00")
    assert quantize_money(Decimal("1200")) == Decimal("1200.00")


def test_quantize_quantity_rounds_to_three_decimals():
    assert quantize_quantity("0.0005") == Decimal("0.001")
    assert quantize_quantity("1.5") == Decimal("1.500")
    assert quantize_quantity(60) == Decimal("60.000")


@pytest.mark.parametrize("invalid_price", ["0", "-5", "NaN"])
def test_validate_product_price_rejects_non_positive_values(invalid_price):
    with pytest.raises(BusinessValidationError):
        validate_product_price(invalid_price)


def test_validate_product_price_accepts_positive_values():
    assert validate_product_price("120.5") == Decimal("120.50")


def test_validate_product_quantities_accepts_whole_numbers_for_unite():
    stock, threshold = validate_product_quantities(UnitType.UNITE, "10", "2.0")

    assert stock == Decimal("10.000")
    assert threshold == Decimal("2.000")


@pytest.mark.parametrize(("stock", "threshold"), [("1.5", "0"), ("10", "0.5")])
def test_validate_product_quantities_rejects_decimals_for_unite(stock, threshold):
    with pytest.raises(BusinessValidationError) as exc_info:
        validate_product_quantities(UnitType.UNITE, stock, threshold)

    assert "nombres entiers" in exc_info.value.detail


def test_validate_product_quantities_accepts_decimals_for_poids():
    stock, threshold = validate_product_quantities(UnitType.POIDS, "1.5", "0.25")

    assert stock == Decimal("1.500")
    assert threshold == Decimal("0.250")


@pytest.mark.parametrize(("stock", "threshold"), [("-1", "0"), ("0", "-0.5")])
def test_validate_product_quantities_rejects_negative_values(stock, threshold):
    with pytest.raises(BusinessValidationError):
        validate_product_quantities(UnitType.POIDS, stock, threshold)


def test_escape_like_neutralizes_wildcards():
    assert escape_like("100%_bio\\") == "100\\%\\_bio\\\\"
    assert escape_like("tomate") == "tomate"
