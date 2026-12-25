"""SQLAlchemy 2 ORM models for the PanierLocal MVP (Week 1: User, Product)."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.database import Base
from app.enums import Category, Role, UnitType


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
