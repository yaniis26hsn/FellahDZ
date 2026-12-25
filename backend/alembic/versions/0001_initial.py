"""Initial schema: users and products (Week 1).

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-25

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.models import DecimalType

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("farm_name", sa.String(length=160), nullable=True),
        sa.Column(
            "role",
            sa.Enum(
                "client",
                "producteur",
                name="role_enum",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("producer_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "category",
            sa.Enum(
                "fruits",
                "legumes",
                "autres",
                name="category_enum",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "unit_type",
            sa.Enum(
                "unite",
                "poids",
                name="unit_type_enum",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("price_per_unit", DecimalType(12, 2), nullable=False),
        sa.Column("stock", DecimalType(12, 3), nullable=False),
        sa.Column("is_fresh", sa.Boolean(), nullable=False),
        sa.Column("harvest_date", sa.DateTime(), nullable=True),
        sa.Column("waste_threshold", DecimalType(12, 3), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["producer_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_products_name", "products", ["name"], unique=False)
    op.create_index(
        "ix_products_producer_active", "products", ["producer_id", "is_active"], unique=False
    )
    op.create_index(
        "ix_products_category_active", "products", ["category", "is_active"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_products_category_active", table_name="products")
    op.drop_index("ix_products_producer_active", table_name="products")
    op.drop_index("ix_products_name", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
