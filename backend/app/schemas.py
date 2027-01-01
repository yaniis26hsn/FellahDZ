"""Pydantic v2 request/response schemas (validation + JSON serialization)."""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from app.enums import Category, OrderStatus, Role, SubOrderStatus, UnitType

PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
NonNegativeQuantity = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=3)]
PositiveQuantity = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3)]

UNITE_INTEGER_MESSAGE = (
    "Pour un produit vendu à l'unité, le stock et le seuil anti-gaspi "
    "doivent être des nombres entiers."
)


def _normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _to_naive_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(UTC).replace(tzinfo=None)
    return value


def _check_unite_integer_quantities(
    unit_type: UnitType | None, stock: Decimal | None, waste_threshold: Decimal | None
) -> None:
    if unit_type is not UnitType.UNITE:
        return
    for value in (stock, waste_threshold):
        if value is not None and value != value.to_integral_value():
            raise ValueError(UNITE_INTEGER_MESSAGE)


def validate_positive_quantity(value: object) -> object:
    """Validate a cart/order quantity independently of the product unit type."""
    if not isinstance(value, (int, float, str, Decimal)) or isinstance(value, bool):
        return value
    try:
        decimal_value = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("La quantité doit être un nombre décimal valide.") from exc
    if not decimal_value.is_finite():
        raise ValueError("La quantité doit être un nombre fini.")
    if decimal_value <= 0:
        raise ValueError("La quantité doit être strictement positive.")
    if decimal_value > Decimal("9999999.999"):
        raise ValueError("La quantité est trop élevée.")
    exponent = decimal_value.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -3:
        raise ValueError("La quantité doit comporter au plus 3 décimales.")
    return decimal_value


# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=120)
    role: Role
    farm_name: str | None = Field(default=None, max_length=160)

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: object) -> object:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def _password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Le mot de passe ne doit pas dépasser 72 octets.")
        return value

    @field_validator("full_name")
    @classmethod
    def _clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Le nom complet doit contenir au moins 2 caractères.")
        return cleaned

    @field_validator("farm_name")
    @classmethod
    def _clean_farm_name(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @model_validator(mode="after")
    def _validate_role_fields(self) -> "UserRegister":
        if self.role is Role.PRODUCTEUR and not self.farm_name:
            raise ValueError("Le nom de l'exploitation est obligatoire pour un producteur.")
        if self.role is Role.CLIENT:
            self.farm_name = None
        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: object) -> object:
        return _normalize_email(value)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: Role
    farm_name: str | None
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserOut


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #


class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    category: Category
    unit_type: UnitType
    price_per_unit: PositiveMoney
    stock: NonNegativeQuantity
    is_fresh: bool = True
    harvest_date: datetime | None = None
    waste_threshold: NonNegativeQuantity = Decimal("0")

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Le nom du produit doit contenir au moins 2 caractères.")
        return cleaned

    @field_validator("description")
    @classmethod
    def _clean_description(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("harvest_date")
    @classmethod
    def _normalize_harvest_date(cls, value: datetime | None) -> datetime | None:
        return _to_naive_utc(value)

    @model_validator(mode="after")
    def _validate_unit_quantities(self) -> "ProductBase":
        _check_unite_integer_quantities(self.unit_type, self.stock, self.waste_threshold)
        return self


class ProductCreate(ProductBase):
    pass


_PRODUCT_UPDATE_NON_NULLABLE = (
    "name",
    "category",
    "unit_type",
    "price_per_unit",
    "stock",
    "is_fresh",
    "waste_threshold",
    "is_active",
)


class ProductUpdate(BaseModel):
    """Partial update: only the provided fields are applied."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    category: Category | None = None
    unit_type: UnitType | None = None
    price_per_unit: PositiveMoney | None = None
    stock: NonNegativeQuantity | None = None
    is_fresh: bool | None = None
    harvest_date: datetime | None = None
    waste_threshold: NonNegativeQuantity | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def _clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Le nom du produit doit contenir au moins 2 caractères.")
        return cleaned

    @field_validator("description")
    @classmethod
    def _clean_description(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("harvest_date")
    @classmethod
    def _normalize_harvest_date(cls, value: datetime | None) -> datetime | None:
        return _to_naive_utc(value)

    @model_validator(mode="after")
    def _validate_update(self) -> "ProductUpdate":
        for field in self.model_fields_set:
            if field in _PRODUCT_UPDATE_NON_NULLABLE and getattr(self, field) is None:
                raise ValueError(f"Le champ « {field} » ne peut pas être nul.")
        _check_unite_integer_quantities(self.unit_type, self.stock, self.waste_threshold)
        return self


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    producer_id: int
    producer_name: str
    farm_name: str | None
    name: str
    description: str | None
    category: Category
    unit_type: UnitType
    price_per_unit: Decimal
    discount_percent: int = 0
    final_unit_price: Decimal = Decimal("0.00")
    is_anti_waste: bool = False
    is_seasonal: bool = False
    stock: Decimal
    is_fresh: bool
    harvest_date: datetime | None
    waste_threshold: Decimal
    is_active: bool
    created_at: datetime

    @field_serializer("price_per_unit", "final_unit_price")
    def _serialize_price(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")

    @field_serializer("stock", "waste_threshold")
    def _serialize_quantity(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.001")), "f")


class ProductListOut(BaseModel):
    items: list[ProductOut]
    total: int
    limit: int
    offset: int


# --------------------------------------------------------------------------- #
# Cart
# --------------------------------------------------------------------------- #


class CartItemCreate(BaseModel):
    product_id: int = Field(ge=1)
    quantity: PositiveQuantity

    @field_validator("quantity", mode="before")
    @classmethod
    def _validate_quantity(cls, value: object) -> object:
        return validate_positive_quantity(value)


class CartItemUpdate(BaseModel):
    quantity: PositiveQuantity

    @field_validator("quantity", mode="before")
    @classmethod
    def _validate_quantity(cls, value: object) -> object:
        return validate_positive_quantity(value)


class CartItemOut(BaseModel):
    id: int
    product: ProductOut
    quantity: Decimal
    line_subtotal: Decimal
    line_discount: Decimal
    line_total: Decimal

    @field_serializer("quantity")
    def _serialize_quantity(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.001")), "f")

    @field_serializer("line_subtotal", "line_discount", "line_total")
    def _serialize_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")


class CartOut(BaseModel):
    id: int | None
    items: list[CartItemOut]
    item_count: int
    subtotal: Decimal
    total_discount: Decimal
    total: Decimal

    @field_serializer("subtotal", "total_discount", "total")
    def _serialize_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")


# --------------------------------------------------------------------------- #
# Orders and sub-orders
# --------------------------------------------------------------------------- #


class SubOrderItemOut(BaseModel):
    id: int
    product_id: int | None
    product_name: str
    unit_type: UnitType
    quantity: Decimal
    unit_price: Decimal
    discount_percent: int
    final_unit_price: Decimal
    line_total: Decimal

    @field_serializer("quantity")
    def _serialize_quantity(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.001")), "f")

    @field_serializer("unit_price", "final_unit_price", "line_total")
    def _serialize_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")


class SubOrderOut(BaseModel):
    id: int
    order_id: int
    order_reference: str
    client_id: int
    client_name: str
    producer_id: int
    producer_name: str
    farm_name: str | None
    status: SubOrderStatus
    subtotal: Decimal
    total_discount: Decimal
    total: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[SubOrderItemOut]

    @field_serializer("subtotal", "total_discount", "total")
    def _serialize_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")


class SubOrderListOut(BaseModel):
    items: list[SubOrderOut]
    total: int
    limit: int
    offset: int


class SubOrderStatusUpdate(BaseModel):
    status: SubOrderStatus


class OrderOut(BaseModel):
    id: int
    reference: str
    client_id: int
    status: OrderStatus
    total_amount: Decimal
    total_discount: Decimal
    created_at: datetime
    sub_orders: list[SubOrderOut]

    @field_serializer("total_amount", "total_discount")
    def _serialize_money(self, value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), "f")


class OrderListOut(BaseModel):
    items: list[OrderOut]
    total: int
    limit: int
    offset: int


# --------------------------------------------------------------------------- #
# Seasonality
# --------------------------------------------------------------------------- #


class SeasonalEntryOut(BaseModel):
    normalized_name: str
    display_name: str
    months: list[int]


class SeasonalListOut(BaseModel):
    items: list[SeasonalEntryOut]
    total: int
