"""Unit tests for dynamic anti-waste pricing (no database)."""

from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

from app.services.pricing import compute_line_totals, compute_pricing, quantize_money

NOW = datetime(2027, 1, 10, 12, 0, 0)


def _product(**overrides):
    values = {
        "price_per_unit": Decimal("140.00"),
        "stock": Decimal("60.000"),
        "waste_threshold": Decimal("10.000"),
        "is_fresh": True,
        "harvest_date": NOW - timedelta(hours=72),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_anti_waste_applies_strictly_after_48h_and_above_threshold():
    pricing = compute_pricing(_product(), now=NOW)

    assert pricing.is_anti_waste is True
    assert pricing.discount_percent == 40
    assert pricing.unit_price == Decimal("140.00")
    assert pricing.final_unit_price == Decimal("84.00")


def test_anti_waste_boundaries_are_strict():
    exactly_48h = compute_pricing(_product(harvest_date=NOW - timedelta(hours=48)), now=NOW)
    assert exactly_48h.discount_percent == 0
    assert exactly_48h.final_unit_price == Decimal("140.00")
    assert exactly_48h.is_anti_waste is False

    above_48h = compute_pricing(
        _product(harvest_date=NOW - timedelta(hours=48, seconds=1)), now=NOW
    )
    assert above_48h.discount_percent == 40

    at_threshold = compute_pricing(
        _product(stock=Decimal("10.000"), waste_threshold=Decimal("10.000")), now=NOW
    )
    assert at_threshold.discount_percent == 0


def test_anti_waste_requires_fresh_product_and_harvest_date():
    not_fresh = compute_pricing(_product(is_fresh=False), now=NOW)
    assert not_fresh.discount_percent == 0

    no_harvest = compute_pricing(_product(harvest_date=None), now=NOW)
    assert no_harvest.discount_percent == 0

    zero_stock = compute_pricing(_product(stock=Decimal("0.000")), now=NOW)
    assert zero_stock.discount_percent == 0


def test_anti_waste_rounds_half_up_and_line_totals():
    pricing = compute_pricing(_product(price_per_unit=Decimal("99.99")), now=NOW)
    assert pricing.final_unit_price == Decimal("59.99")

    totals = compute_line_totals(Decimal("140.00"), Decimal("84.00"), Decimal("1.5"))
    assert totals.subtotal == Decimal("210.00")
    assert totals.discount == Decimal("84.00")
    assert totals.total == Decimal("126.00")
    assert quantize_money("10.005") == Decimal("10.01")
