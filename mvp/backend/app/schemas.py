from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models import (
    Category,
    OrderStatus,
    Role,
    SubOrderStatus,
    UnitType,
)


# ---------- Auth ----------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=120)
    farm_name: str | None = Field(default=None, max_length=120)
    role: Role = Role.CLIENT

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Le nom complet est trop court.")
        return cleaned

    @field_validator("farm_name")
    @classmethod
    def clean_farm_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        return cleaned or None

    @model_validator(mode="after")
    def farm_name_required_for_producer(self):
        if self.role == Role.PRODUCTEUR and not self.farm_name:
            raise ValueError("Le nom de l'exploitation est obligatoire pour un producteur.")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    farm_name: str | None
    role: Role
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Products ----------
class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category: Category = Category.AUTRES
    unit_type: UnitType
    price_per_unit: Decimal = Field(gt=0, le=1_000_000, max_digits=10, decimal_places=2)
    stock: Decimal = Field(ge=0, le=1_000_000, max_digits=10, decimal_places=3)
    is_fresh: bool = False
    harvest_date: datetime | None = None
    waste_threshold: Decimal = Field(
        default=Decimal("0"), ge=0, le=1_000_000, max_digits=10, decimal_places=3
    )

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Le nom du produit est trop court.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("harvest_date")
    @classmethod
    def normalize_harvest_date(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is not None:
            value = value.astimezone(UTC).replace(tzinfo=None)
        return value

    @model_validator(mode="after")
    def validate_business_rules(self):
        if self.unit_type == UnitType.UNITE and self.stock != self.stock.to_integral_value():
            raise ValueError("Un produit vendu à l'unité doit avoir un stock entier.")
        if self.is_fresh and self.harvest_date is None:
            raise ValueError("La date de récolte est obligatoire pour un produit frais.")
        return self


class ProductCreate(ProductBase):
    pass


class ProductOut(BaseModel):
    id: int
    producer_id: int
    producer_name: str
    farm_name: str | None
    name: str
    description: str | None
    category: Category
    unit_type: UnitType
    price_per_unit: Decimal
    final_price: Decimal
    discount_percent: int
    is_anti_waste: bool
    is_in_season: bool
    season_months: list[int]
    stock: Decimal
    is_fresh: bool
    harvest_date: datetime | None
    waste_threshold: Decimal
    is_active: bool
    created_at: datetime


class SeasonEntryOut(BaseModel):
    normalized_name: str
    display_name: str
    months: list[int]
    in_season: bool


# ---------- Cart ----------
class CartItemAdd(BaseModel):
    product_id: int
    quantity: Decimal = Field(gt=0, le=100_000, max_digits=10, decimal_places=3)


class CartItemUpdate(BaseModel):
    quantity: Decimal = Field(gt=0, le=100_000, max_digits=10, decimal_places=3)


class CartLineOut(BaseModel):
    item_id: int
    product_id: int
    product_name: str
    producer_id: int
    producer_name: str
    farm_name: str | None
    category: Category
    unit_type: UnitType
    quantity: Decimal
    unit_price: Decimal
    final_unit_price: Decimal
    discount_percent: int
    line_total: Decimal
    is_anti_waste: bool
    stock: Decimal
    is_active: bool


class CartProducerGroupOut(BaseModel):
    producer_id: int
    producer_name: str
    farm_name: str | None
    lines: list[CartLineOut]
    subtotal: Decimal
    discount_total: Decimal
    total: Decimal


class CartOut(BaseModel):
    id: int | None
    item_count: int
    subtotal: Decimal
    discount_total: Decimal
    total: Decimal
    groups: list[CartProducerGroupOut]


# ---------- Orders ----------
class SubOrderStatusUpdate(BaseModel):
    status: SubOrderStatus


class OrderItemOut(BaseModel):
    product_id: int | None
    product_name: str
    unit_type: UnitType
    quantity: Decimal
    unit_price: Decimal
    discount_percent: int
    final_unit_price: Decimal
    line_total: Decimal


class SubOrderOut(BaseModel):
    id: int
    order_id: int
    order_reference: str
    producer_id: int
    producer_name: str
    farm_name: str | None
    client_name: str | None
    status: SubOrderStatus
    next_statuses: list[SubOrderStatus]
    subtotal: Decimal
    total_discount: Decimal
    total: Decimal
    items: list[OrderItemOut]
    created_at: datetime
    updated_at: datetime


class OrderOut(BaseModel):
    id: int
    reference: str
    client_id: int
    client_name: str
    status: OrderStatus
    subtotal: Decimal
    total_discount: Decimal
    total_amount: Decimal
    created_at: datetime
    sub_orders: list[SubOrderOut]
