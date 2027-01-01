"""Sprint 1 business schema: cart, orders, sub-orders, seasonality.

Revision ID: 0002_cart_orders_seasonality
Revises: 0001_initial
Create Date: 2027-01-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.models import DecimalType

revision: str = "0002_cart_orders_seasonality"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "carts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_carts_client_id", "carts", ["client_id"], unique=True)

    op.create_table(
        "cart_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cart_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", DecimalType(12, 3), nullable=False),
        sa.ForeignKeyConstraint(["cart_id"], ["carts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cart_id", "product_id", name="uq_cart_items_cart_product"),
    )
    op.create_index("ix_cart_items_cart_id", "cart_items", ["cart_id"], unique=False)
    op.create_index("ix_cart_items_product_id", "cart_items", ["product_id"], unique=False)

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(length=32), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("total_amount", DecimalType(12, 2), nullable=False),
        sa.Column("total_discount", DecimalType(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_orders_reference", "orders", ["reference"], unique=True)
    op.create_index(
        "ix_orders_client_created", "orders", ["client_id", "created_at"], unique=False
    )

    op.create_table(
        "sub_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("producer_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "en_attente",
                "acceptee",
                "en_preparation",
                "prete",
                "livree",
                "refusee",
                name="sub_order_status_enum",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("subtotal", DecimalType(12, 2), nullable=False),
        sa.Column("total_discount", DecimalType(12, 2), nullable=False),
        sa.Column("total", DecimalType(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["producer_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sub_orders_order_id", "sub_orders", ["order_id"], unique=False)
    op.create_index(
        "ix_sub_orders_producer_status",
        "sub_orders",
        ["producer_id", "status"],
        unique=False,
    )
    op.create_index("ix_sub_orders_status", "sub_orders", ["status"], unique=False)

    op.create_table(
        "sub_order_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sub_order_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("product_name", sa.String(length=160), nullable=False),
        sa.Column(
            "unit_type",
            sa.Enum(
                "unite",
                "poids",
                name="sub_order_item_unit_type_enum",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("quantity", DecimalType(12, 3), nullable=False),
        sa.Column("unit_price", DecimalType(12, 2), nullable=False),
        sa.Column("discount_percent", sa.Integer(), nullable=False),
        sa.Column("final_unit_price", DecimalType(12, 2), nullable=False),
        sa.Column("line_total", DecimalType(12, 2), nullable=False),
        sa.ForeignKeyConstraint(["sub_order_id"], ["sub_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_sub_order_items_product_id", "sub_order_items", ["product_id"], unique=False
    )
    op.create_index(
        "ix_sub_order_items_sub_order_id",
        "sub_order_items",
        ["sub_order_id"],
        unique=False,
    )

    op.create_table(
        "seasonal_calendar",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("normalized_name", sa.String(length=160), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("months", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_seasonal_calendar_normalized_name",
        "seasonal_calendar",
        ["normalized_name"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_seasonal_calendar_normalized_name", table_name="seasonal_calendar"
    )
    op.drop_table("seasonal_calendar")

    op.drop_index("ix_sub_order_items_sub_order_id", table_name="sub_order_items")
    op.drop_index("ix_sub_order_items_product_id", table_name="sub_order_items")
    op.drop_table("sub_order_items")

    op.drop_index("ix_sub_orders_status", table_name="sub_orders")
    op.drop_index("ix_sub_orders_producer_status", table_name="sub_orders")
    op.drop_index("ix_sub_orders_order_id", table_name="sub_orders")
    op.drop_table("sub_orders")

    op.drop_index("ix_orders_client_created", table_name="orders")
    op.drop_index("ix_orders_reference", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_cart_items_product_id", table_name="cart_items")
    op.drop_index("ix_cart_items_cart_id", table_name="cart_items")
    op.drop_table("cart_items")

    op.drop_index("ix_carts_client_id", table_name="carts")
    op.drop_table("carts")
