"""SQLAlchemy 2 ORM models for the PanierLocal MVP (Sprint 1)."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.database import Base
from app.enums import Category, Role, SubOrderStatus, UnitType


def utcnow() -> datetime:
    """Return a naive UTC timestamp, portable between SQLite and PostgreSQL."""
    return datetime.now(UTC).replace(tzinfo=None)


class DecimalType(TypeDecorator):
    """Portable fixed-scale Decimal: NUMERIC on PostgreSQL, exact text on SQLite.

    SQLite has no native decimal type, so values are stored as fixed-scale strings
    (no float rounding) and always come back as quantized ``Decimal`` objects.
    """

    impl = String(40)
    cache_ok = True

    def __init__(self, precision: int = 12, scale: int = 2) -> None:
        super().__init__()
        self.precision = precision
        self.scale = scale
        self._quantum = Decimal(1).scaleb(-scale)

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String(40))
        return dialect.type_descriptor(Numeric(self.precision, self.scale))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        decimal_value = value if isinstance(value, Decimal) else Decimal(str(value))
        quantized = decimal_value.quantize(self._quantum, rounding=ROUND_HALF_UP)
        if dialect.name == "sqlite":
            return format(quantized, "f")
        return quantized

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return Decimal(str(value)).quantize(self._quantum, rounding=ROUND_HALF_UP)


def enum_column(enum_cls: type[Enum], name: str, length: int = 20) -> SAEnum:
    """Non-native enum persisted by value with a CHECK constraint (portable)."""
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda cls: [member.value for member in cls],
        length=length,
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    farm_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    role: Mapped[Role] = mapped_column(enum_column(Role, "role_enum"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    products: Mapped[list["Product"]] = relationship(back_populates="producer")
    cart: Mapped["Cart | None"] = relationship(
        back_populates="client", cascade="all, delete-orphan", uselist=False
    )
    orders: Mapped[list["Order"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )
    sub_orders: Mapped[list["SubOrder"]] = relationship(back_populates="producer")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_producer_active", "producer_id", "is_active"),
        Index("ix_products_category_active", "category", "is_active"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    producer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[Category] = mapped_column(
        enum_column(Category, "category_enum"), nullable=False
    )
    unit_type: Mapped[UnitType] = mapped_column(
        enum_column(UnitType, "unit_type_enum"), nullable=False
    )
    price_per_unit: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    stock: Mapped[Decimal] = mapped_column(DecimalType(12, 3), nullable=False, default=Decimal("0"))
    is_fresh: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    harvest_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    waste_threshold: Mapped[Decimal] = mapped_column(
        DecimalType(12, 3), nullable=False, default=Decimal("0")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    producer: Mapped[User] = relationship(back_populates="products")

    @property
    def producer_name(self) -> str:
        return self.producer.full_name if self.producer is not None else ""

    @property
    def farm_name(self) -> str | None:
        return self.producer.farm_name if self.producer is not None else None

    def compute_pricing(self, now: datetime | None = None):
        """Return dynamic pricing for this product (see services.pricing)."""
        from app.services.pricing import compute_pricing

        return compute_pricing(self, now)


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    client: Mapped[User] = relationship(back_populates="cart")
    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart",
        cascade="all, delete-orphan",
        order_by="CartItem.id",
    )


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_product"),
        Index("ix_cart_items_cart_id", "cart_id"),
        Index("ix_cart_items_product_id", "product_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cart_id: Mapped[int] = mapped_column(ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(DecimalType(12, 3), nullable=False)

    cart: Mapped[Cart] = relationship(back_populates="items")
    product: Mapped[Product] = relationship()


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (Index("ix_orders_client_created", "client_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(
        DecimalType(12, 2), nullable=False, default=Decimal("0.00")
    )
    total_discount: Mapped[Decimal] = mapped_column(
        DecimalType(12, 2), nullable=False, default=Decimal("0.00")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    client: Mapped[User] = relationship(back_populates="orders")
    sub_orders: Mapped[list["SubOrder"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="SubOrder.id",
    )

    def derive_status(self):
        """Derive the parent order status from its sub-orders (never stored)."""
        from app.services.order_state import derive_order_status

        return derive_order_status(sub_order.status for sub_order in self.sub_orders)


class SubOrder(Base):
    __tablename__ = "sub_orders"
    __table_args__ = (
        Index("ix_sub_orders_producer_status", "producer_id", "status"),
        Index("ix_sub_orders_order_id", "order_id"),
        Index("ix_sub_orders_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )
    producer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[SubOrderStatus] = mapped_column(
        enum_column(SubOrderStatus, "sub_order_status_enum"), nullable=False
    )
    subtotal: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    total_discount: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    total: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    order: Mapped[Order] = relationship(back_populates="sub_orders")
    producer: Mapped[User] = relationship(back_populates="sub_orders")
    items: Mapped[list["SubOrderItem"]] = relationship(
        back_populates="sub_order",
        cascade="all, delete-orphan",
        order_by="SubOrderItem.id",
    )

    def apply_transition(self, target: SubOrderStatus) -> bool:
        """Apply an allowed state transition; forbidden ones raise 409."""
        from app.services.order_state import validate_transition

        new_status = validate_transition(self.status, target)
        self.status = new_status
        self.updated_at = utcnow()
        return True


class SubOrderItem(Base):
    __tablename__ = "sub_order_items"
    __table_args__ = (
        Index("ix_sub_order_items_sub_order_id", "sub_order_id"),
        Index("ix_sub_order_items_product_id", "product_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sub_order_id: Mapped[int] = mapped_column(
        ForeignKey("sub_orders.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    unit_type: Mapped[UnitType] = mapped_column(
        enum_column(UnitType, "sub_order_item_unit_type_enum"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(DecimalType(12, 3), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    discount_percent: Mapped[int] = mapped_column(nullable=False, default=0)
    final_unit_price: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(DecimalType(12, 2), nullable=False)

    sub_order: Mapped[SubOrder] = relationship(back_populates="items")
    product: Mapped[Product | None] = relationship()


class SeasonalCalendar(Base):
    __tablename__ = "seasonal_calendar"

    id: Mapped[int] = mapped_column(primary_key=True)
    normalized_name: Mapped[str] = mapped_column(
        String(160), unique=True, index=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    months: Mapped[str] = mapped_column(String(64), nullable=False)

    def month_numbers(self) -> tuple[int, ...]:
        """Return the stored month numbers (1-12) as a sorted tuple."""
        result: set[int] = set()
        for part in self.months.split(","):
            token = part.strip()
            if token.isdigit():
                month = int(token)
                if 1 <= month <= 12:
                    result.add(month)
        return tuple(sorted(result))

    def is_in_season(self, month: int) -> bool:
        return month in self.month_numbers()
