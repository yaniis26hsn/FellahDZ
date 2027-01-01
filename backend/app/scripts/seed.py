"""Idempotent seed script: demo accounts, 8 realistic products and seasonality.

Run from ``backend/`` after applying migrations:

    python -m app.scripts.seed
"""

import sys
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.enums import Category, Role, UnitType
from app.models import Product, User, utcnow
from app.security import hash_password
from app.services.products import (
    quantize_money,
    quantize_quantity,
    validate_product_price,
    validate_product_quantities,
)
from app.services.seasonality import import_seasonality

DEMO_PASSWORD_CLIENT = "Client123!"
DEMO_PASSWORD_PRODUCER = "Prod123!"

SEED_USERS: list[dict[str, str | Role | None]] = [
    {
        "email": "client@panierlocal.dz",
        "password": DEMO_PASSWORD_CLIENT,
        "full_name": "Amina Benali",
        "role": Role.CLIENT,
        "farm_name": None,
    },
    {
        "email": "producteur@panierlocal.dz",
        "password": DEMO_PASSWORD_PRODUCER,
        "full_name": "Karim Bensaid",
        "role": Role.PRODUCTEUR,
        "farm_name": "Ferme El Baraka",
    },
    {
        "email": "producteur2@panierlocal.dz",
        "password": DEMO_PASSWORD_PRODUCER,
        "full_name": "Yasmine Saidi",
        "role": Role.PRODUCTEUR,
        "farm_name": "Jardins de la Mitidja",
    },
]

# harvest_hours_ago is relative to the run time so the anti-waste demo data stays meaningful.
SEED_PRODUCTS: list[dict[str, object]] = [
    {
        "producer_email": "producteur@panierlocal.dz",
        "name": "Miel de jujubier",
        "description": "Miel de jujubier récolté dans les montagnes de Ghardaïa, pot de 500 g.",
        "category": Category.AUTRES,
        "unit_type": UnitType.UNITE,
        "price_per_unit": Decimal("1200.00"),
        "stock": Decimal("24"),
        "is_fresh": False,
        "harvest_hours_ago": None,
        "waste_threshold": Decimal("0"),
    },
    {
        "producer_email": "producteur@panierlocal.dz",
        "name": "Tomates de campagne",
        "description": "Tomates fermes et parfumées, cultivées en plein champ à Tipaza.",
        "category": Category.LEGUMES,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("140.00"),
        "stock": Decimal("60"),
        "is_fresh": True,
        "harvest_hours_ago": 72,
        "waste_threshold": Decimal("10"),
    },
    {
        "producer_email": "producteur@panierlocal.dz",
        "name": "Pommes de terre de Bouharoun",
        "description": "Pommes de terre nouvelles, idéales pour les plats du quotidien.",
        "category": Category.LEGUMES,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("75.00"),
        "stock": Decimal("180"),
        "is_fresh": True,
        "harvest_hours_ago": 24,
        "waste_threshold": Decimal("20"),
    },
    {
        "producer_email": "producteur@panierlocal.dz",
        "name": "Fraises de Chlef",
        "description": "Fraises cueillies à maturité, sucrées et fondantes.",
        "category": Category.FRUITS,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("380.00"),
        "stock": Decimal("25"),
        "is_fresh": True,
        "harvest_hours_ago": 12,
        "waste_threshold": Decimal("5"),
    },
    {
        "producer_email": "producteur2@panierlocal.dz",
        "name": "Oranges de Blida",
        "description": "Oranges juteuses de la plaine de la Mitidja, vendues au kilo.",
        "category": Category.FRUITS,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("160.00"),
        "stock": Decimal("90"),
        "is_fresh": True,
        "harvest_hours_ago": 30,
        "waste_threshold": Decimal("15"),
    },
    {
        "producer_email": "producteur2@panierlocal.dz",
        "name": "Citrons de Boufarik",
        "description": "Citrons parfumés, parfaits pour les salades et les infusions.",
        "category": Category.FRUITS,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("220.00"),
        "stock": Decimal("35"),
        "is_fresh": True,
        "harvest_hours_ago": 60,
        "waste_threshold": Decimal("8"),
    },
    {
        "producer_email": "producteur2@panierlocal.dz",
        "name": "Poivrons de Mostaganem",
        "description": "Poivrons verts et rouges, croquants et colorés.",
        "category": Category.LEGUMES,
        "unit_type": UnitType.POIDS,
        "price_per_unit": Decimal("130.00"),
        "stock": Decimal("40"),
        "is_fresh": True,
        "harvest_hours_ago": 18,
        "waste_threshold": Decimal("10"),
    },
    {
        "producer_email": "producteur2@panierlocal.dz",
        "name": "Confiture de figues",
        "description": "Confiture artisanale de figues de Kabylie, bocal de 400 g.",
        "category": Category.AUTRES,
        "unit_type": UnitType.UNITE,
        "price_per_unit": Decimal("650.00"),
        "stock": Decimal("18"),
        "is_fresh": False,
        "harvest_hours_ago": None,
        "waste_threshold": Decimal("0"),
    },
]


def _seed_users(db: Session) -> tuple[dict[str, User], int, int]:
    users: dict[str, User] = {}
    created = updated = 0
    for entry in SEED_USERS:
        email = str(entry["email"]).lower()
        role = entry["role"]
        user = db.scalar(select(User).where(User.email == email))
        values = {
            "password": str(entry["password"]),
            "full_name": str(entry["full_name"]),
            "role": role,
            "farm_name": entry["farm_name"],
        }
        if user is None:
            user = User(
                email=email,
                hashed_password=hash_password(values["password"]),
                full_name=values["full_name"],
                role=role,
                farm_name=values["farm_name"],
            )
            db.add(user)
            created += 1
        else:
            user.hashed_password = hash_password(values["password"])
            user.full_name = values["full_name"]
            user.role = role
            user.farm_name = values["farm_name"]
            updated += 1
        db.flush()
        users[email] = user
    return users, created, updated


def _product_fields(entry: dict[str, object], now: datetime) -> dict[str, object]:
    unit_type = entry["unit_type"]
    assert isinstance(unit_type, UnitType)
    price = validate_product_price(entry["price_per_unit"])  # type: ignore[arg-type]
    stock, threshold = validate_product_quantities(
        unit_type, entry["stock"], entry["waste_threshold"]  # type: ignore[arg-type]
    )
    hours_ago = entry["harvest_hours_ago"]
    harvest_date = (
        (now - timedelta(hours=int(hours_ago))).replace(microsecond=0)
        if isinstance(hours_ago, int)
        else None
    )
    return {
        "description": entry["description"],
        "category": entry["category"],
        "unit_type": unit_type,
        "price_per_unit": quantize_money(price),
        "stock": quantize_quantity(stock),
        "is_fresh": bool(entry["is_fresh"]),
        "harvest_date": harvest_date,
        "waste_threshold": quantize_quantity(threshold),
        "is_active": True,
    }


def _seed_products(db: Session, users: dict[str, User]) -> tuple[int, int]:
    now = utcnow()
    created = updated = 0
    for entry in SEED_PRODUCTS:
        producer = users[str(entry["producer_email"]).lower()]
        fields = _product_fields(entry, now)
        name = str(entry["name"])
        product = db.scalar(
            select(Product).where(Product.producer_id == producer.id, Product.name == name)
        )
        if product is None:
            db.add(Product(producer_id=producer.id, name=name, **fields))
            created += 1
        else:
            product.name = name
            for key, value in fields.items():
                setattr(product, key, value)
            product.updated_at = now
            updated += 1
    return created, updated


def seed_database(db: Session) -> dict[str, int]:
    """Upsert demo users, products and seasonal calendar; safe to run repeatedly."""
    try:
        users, users_created, users_updated = _seed_users(db)
        products_created, products_updated = _seed_products(db, users)
        season_report = import_seasonality(db, commit=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "users_created": users_created,
        "users_updated": users_updated,
        "products_created": products_created,
        "products_updated": products_updated,
        "seasons_created": season_report.entries_created,
        "seasons_updated": season_report.entries_updated,
        "seasons_unchanged": season_report.entries_unchanged,
    }


def main() -> int:
    db = SessionLocal()
    try:
        summary = seed_database(db)
    except OperationalError as exc:
        print(
            "Base de données non initialisée. Exécutez d'abord : alembic upgrade head",
            file=sys.stderr,
        )
        print(f"Détail : {exc.orig}", file=sys.stderr)
        return 1
    except SQLAlchemyError as exc:
        print(f"Échec du seed : {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(
        "Seed terminé : "
        f"{summary['users_created']} utilisateur(s) créé(s), "
        f"{summary['users_updated']} mis à jour ; "
        f"{summary['products_created']} produit(s) créé(s), "
        f"{summary['products_updated']} mis à jour ; "
        f"{summary['seasons_created']} saison(s) créée(s), "
        f"{summary['seasons_updated']} mise(s) à jour."
    )
    print("Comptes de démonstration :")
    print(f"  client@panierlocal.dz / {DEMO_PASSWORD_CLIENT}")
    print(f"  producteur@panierlocal.dz / {DEMO_PASSWORD_PRODUCER}")
    print(f"  producteur2@panierlocal.dz / {DEMO_PASSWORD_PRODUCER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
