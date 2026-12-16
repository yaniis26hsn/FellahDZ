from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Naive UTC timestamp (portable across SQLite and PostgreSQL)."""
    return datetime.now(UTC).replace(tzinfo=None)


class NumericDecimal(TypeDecorator):
    """Decimal stored as NUMERIC on PostgreSQL and rounded float on SQLite."""

    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int = 10, scale: int = 2):
        self.precision = precision
        self.scale = scale
        self._quant = Decimal(1).scaleb(-scale)
        super().__init__(precision, scale)

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(Float())
        return dialect.type_descriptor(Numeric(self.precision, self.scale))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        dec = Decimal(str(value)).quantize(self._quant, rounding=ROUND_HALF_UP)
        return float(dec) if dialect.name == "sqlite" else dec

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return Decimal(str(value)).quantize(self._quant, rounding=ROUND_HALF_UP)


Money = NumericDecimal(10, 2)
Quantity = NumericDecimal(10, 3)


class Role(StrEnum):
    CLIENT = "client"
    PRODUCTEUR = "producteur"


class UnitType(StrEnum):
    UNITE = "unite"
    POIDS = "poids"


class Category(StrEnum):
    FRUITS = "fruits"
    LEGUMES = "legumes"
    AUTRES = "autres"


class SubOrderStatus(StrEnum):
    EN_ATTENTE = "en_attente"
    ACCEPTEE = "acceptee"
    EN_PREPARATION = "en_preparation"
    PRETE = "prete"
    LIVREE = "livree"
    REFUSEE = "refusee"


class OrderStatus(StrEnum):
    EN_ATTENTE = "en_attente"
    EN_COURS = "en_cours"
    LIVREE = "livree"
    REFUSEE = "refusee"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    farm_name: Mapped[str | None] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=Role.CLIENT.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    products: Mapped[list["Product"]] = relationship(back_populates="producer")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    producer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20), default=Category.AUTRES.value)
    unit_type: Mapped[str] = mapped_column(String(10), nullable=False)
    price_per_unit: Mapped[Decimal] = mapped_column(Money, nullable=False)
    stock: Mapped[Decimal] = mapped_column(Quantity, nullable=False, default=0)
    is_fresh: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    harvest_date: Mapped[datetime | None] = mapped_column(DateTime)
    waste_threshold: Mapped[Decimal] = mapped_column(Quantity, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    producer: Mapped["User"] = relationship(back_populates="products")


class SeasonalCalendar(Base):
    __tablename__ = "seasonal_calendar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    normalized_name: Mapped[str] = mapped_column(
        String(120), unique=True, index=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    months: Mapped[str] = mapped_column(String(60), nullable=False)


class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    items: Mapped[list["CartItem"]] = relationship(
        back_populates="cart", cascade="all, delete-orphan"
    )


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("cart_id", "product_id", name="uq_cart_product"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cart_id: Mapped[int] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Quantity, nullable=False)

    cart: Mapped["Cart"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reference: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    total_discount: Mapped[Decimal] = mapped_column(Money, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    client: Mapped["User"] = relationship()
    sub_orders: Mapped[list["SubOrder"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="SubOrder.id"
    )


class SubOrder(Base):
    __tablename__ = "sub_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    producer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SubOrderStatus.EN_ATTENTE.value, index=True
    )
    subtotal: Mapped[Decimal] = mapped_column(Money, nullable=False)
    total_discount: Mapped[Decimal] = mapped_column(Money, nullable=False, default=0)
    total: Mapped[Decimal] = mapped_column(Money, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    order: Mapped["Order"] = relationship(back_populates="sub_orders")
    producer: Mapped["User"] = relationship()
    items: Mapped[list["SubOrderItem"]] = relationship(
        back_populates="sub_order", cascade="all, delete-orphan", order_by="SubOrderItem.id"
    )


class SubOrderItem(Base):
    __tablename__ = "sub_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sub_order_id: Mapped[int] = mapped_column(
        ForeignKey("sub_orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    product_name: Mapped[str] = mapped_column(String(120), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Quantity, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Money, nullable=False)
    discount_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    final_unit_price: Mapped[Decimal] = mapped_column(Money, nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Money, nullable=False)

    sub_order: Mapped["SubOrder"] = relationship(back_populates="items")
