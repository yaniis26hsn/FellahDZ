"""Unit tests for Pydantic validation rules (no database)."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas import ProductCreate, ProductUpdate, UserRegister


def test_product_create_cleans_name_and_description():
    product = ProductCreate(
        name="  Tomates   de campagne ",
        description="  Fraîches  du champ  ",
        category="legumes",
        unit_type="poids",
        price_per_unit="140",
        stock="1.5",
    )

    assert product.name == "Tomates de campagne"
    assert product.description == "Fraîches du champ"
    assert product.price_per_unit == Decimal("140")
    assert product.stock == Decimal("1.5")
    assert product.waste_threshold == Decimal("0")


def test_product_create_rejects_decimal_stock_for_unite():
    with pytest.raises(ValidationError) as exc_info:
        ProductCreate(
            name="Miel",
            category="autres",
            unit_type="unite",
            price_per_unit="1200",
            stock="1.5",
        )

    assert "nombres entiers" in str(exc_info.value)


def test_product_create_accepts_whole_number_stock_for_unite():
    product = ProductCreate(
        name="Miel",
        category="autres",
        unit_type="unite",
        price_per_unit="1200",
        stock="24.000",
        waste_threshold="3",
    )

    assert product.stock == Decimal("24.000")
    assert product.waste_threshold == Decimal("3")


@pytest.mark.parametrize("price", ["0", "-10", "12.345"])
def test_product_create_rejects_invalid_price(price):
    with pytest.raises(ValidationError):
        ProductCreate(
            name="Miel",
            category="autres",
            unit_type="unite",
            price_per_unit=price,
            stock="2",
        )


def test_product_update_rejects_explicit_null_for_required_field():
    with pytest.raises(ValidationError):
        ProductUpdate(price_per_unit=None)

    update = ProductUpdate(description=None)
    assert update.model_dump(exclude_unset=True) == {"description": None}


def test_user_register_requires_farm_name_for_producer_only():
    with pytest.raises(ValidationError):
        UserRegister(
            email="p@example.dz",
            password="Password123!",
            full_name="Karim Bensaid",
            role="producteur",
        )

    client = UserRegister(
        email="  CLIENT@Example.DZ ",
        password="Password123!",
        full_name="  Amina   Benali ",
        role="client",
        farm_name="Should be ignored",
    )
    assert str(client.email) == "client@example.dz"
    assert client.full_name == "Amina Benali"
    assert client.farm_name is None


def test_user_register_rejects_password_over_bcrypt_limit():
    with pytest.raises(ValidationError):
        UserRegister(
            email="client@example.dz",
            password="é" * 40,  # 80 UTF-8 bytes, over bcrypt's 72-byte limit
            full_name="Amina Benali",
            role="client",
        )
