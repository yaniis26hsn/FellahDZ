"""Unit tests for quantity typing (unite integer vs poids decimal kg)."""

from decimal import Decimal

import pytest

from app.enums import UnitType
from app.services.errors import BusinessValidationError
from app.services.quantity import validate_quantity


def test_unite_accepts_whole_numbers():
    assert validate_quantity(UnitType.UNITE, "2") == Decimal("2.000")
    assert validate_quantity(UnitType.UNITE, 3) == Decimal("3.000")


def test_unite_rejects_decimal_quantities():
    with pytest.raises(BusinessValidationError) as exc_info:
        validate_quantity(UnitType.UNITE, "1.5")

    assert exc_info.value.status_code == 422
    assert "entier" in exc_info.value.detail


def test_poids_accepts_decimal_kilograms():
    assert validate_quantity(UnitType.POIDS, "1.5") == Decimal("1.500")
    assert validate_quantity(UnitType.POIDS, "0.250") == Decimal("0.250")


@pytest.mark.parametrize("invalid", ["0", "-1", "1.2345", "NaN", "Infinity"])
def test_quantity_rejects_invalid_values(invalid):
    with pytest.raises(BusinessValidationError) as exc_info:
        validate_quantity(UnitType.POIDS, invalid)

    assert exc_info.value.status_code == 422
