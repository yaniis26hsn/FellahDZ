from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services.pricing import (
    QuantityError,
    compute_pricing,
    line_total,
    validate_quantity,
)

NOW = datetime(2026, 6, 15, 12, 0, 0)


def make_product(**overrides):
    base = {
        "price_per_unit": Decimal("150.00"),
        "is_fresh": True,
        "harvest_date": NOW - timedelta(hours=49),
        "stock": Decimal("40.000"),
        "waste_threshold": Decimal("10.000"),
        "unit_type": "poids",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_anti_waste_applies_after_48h_and_stock_above_threshold():
    pricing = compute_pricing(make_product(), now=NOW)
    assert pricing.is_anti_waste is True
    assert pricing.discount_percent == 40
    assert pricing.unit_price == Decimal("150.00")
    assert pricing.final_price == Decimal("90.00")


def test_no_discount_at_exactly_48h():
    product = make_product(harvest_date=NOW - timedelta(hours=48))
    pricing = compute_pricing(product, now=NOW)
    assert pricing.is_anti_waste is False
    assert pricing.discount_percent == 0
    assert pricing.final_price == Decimal("150.00")


def test_no_discount_when_stock_at_or_below_threshold():
    at_threshold = compute_pricing(make_product(stock=Decimal("10.000")), now=NOW)
    below = compute_pricing(make_product(stock=Decimal("4.000")), now=NOW)
    assert at_threshold.is_anti_waste is False
    assert below.is_anti_waste is False


def test_no_discount_for_non_fresh_or_missing_harvest_date():
    assert compute_pricing(make_product(is_fresh=False), now=NOW).is_anti_waste is False
    assert compute_pricing(make_product(harvest_date=None), now=NOW).is_anti_waste is False


def test_discount_rounds_to_two_decimals():
    pricing = compute_pricing(make_product(price_per_unit=Decimal("99.99")), now=NOW)
    assert pricing.final_price == Decimal("59.99")
    assert line_total(Decimal("1.5"), pricing.final_price) == Decimal("89.99")


def test_validate_quantity_unit_requires_whole_number():
    assert validate_quantity("unite", Decimal("3")) == Decimal("3")
    with pytest.raises(QuantityError):
        validate_quantity("unite", Decimal("1.5"))
    with pytest.raises(QuantityError):
        validate_quantity("unite", Decimal("0"))


def test_validate_quantity_weight_accepts_decimals_up_to_three_places():
    assert validate_quantity("poids", Decimal("1.5")) == Decimal("1.500")
    assert validate_quantity("poids", Decimal("0.250")) == Decimal("0.250")
    with pytest.raises(QuantityError):
        validate_quantity("poids", Decimal("1.2345"))
    with pytest.raises(QuantityError):
        validate_quantity("poids", Decimal("-2"))
