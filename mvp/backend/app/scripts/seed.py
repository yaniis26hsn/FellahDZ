"""Peuplement de la base avec des données de démonstration réalistes.

Usage :
    python -m app.scripts.seed            # crée si vide
    python -m app.scripts.seed --reset    # vide puis recrée
"""

import argparse
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models import (
    Category,
    Product,
    Role,
    UnitType,
    User,
    utcnow,
)
from app.security import hash_password
from app.services.seasonality import import_seasons_csv

DEMO_CLIENT = {"email": "client@panierlocal.dz", "password": "Client123!"}
DEMO_PRODUCERS = [
    {
        "email": "producteur@panierlocal.dz",
        "password": "Prod123!",
        "full_name": "Karim Benali",
        "farm_name": "Ferme El Baraka",
    },
    {
        "email": "producteur2@panierlocal.dz",
        "password": "Prod123!",
        "full_name": "Amina Cherif",
        "farm_name": "Jardins de la Mitidja",
    },
]


def _product(producer_id: int, **kwargs) -> Product:
    defaults = {
        "producer_id": producer_id,
        "description": None,
        "category": Category.LEGUMES.value,
        "unit_type": UnitType.POIDS.value,
        "is_fresh": True,
        "waste_threshold": Decimal("5"),
        "is_active": True,
    }
    defaults.update(kwargs)
    return Product(**defaults)


def seed(reset: bool = False) -> None:
    settings = get_settings()
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    now = utcnow()

    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)) is not None and not reset:
            print("Base déjà peuplée. Utilisez --reset pour la recréer.")
            return

        report = import_seasons_csv(db, settings.seasons_csv_file)

        client = User(
            email=DEMO_CLIENT["email"],
            hashed_password=hash_password(DEMO_CLIENT["password"]),
            full_name="Yacine Haddad",
            role=Role.CLIENT.value,
        )
        p1 = User(
            email=DEMO_PRODUCERS[0]["email"],
            hashed_password=hash_password(DEMO_PRODUCERS[0]["password"]),
            full_name=DEMO_PRODUCERS[0]["full_name"],
            farm_name=DEMO_PRODUCERS[0]["farm_name"],
            role=Role.PRODUCTEUR.value,
        )
        p2 = User(
            email=DEMO_PRODUCERS[1]["email"],
            hashed_password=hash_password(DEMO_PRODUCERS[1]["password"]),
            full_name=DEMO_PRODUCERS[1]["full_name"],
            farm_name=DEMO_PRODUCERS[1]["farm_name"],
            role=Role.PRODUCTEUR.value,
        )
        db.add_all([client, p1, p2])
        db.flush()

        products = [
            # Ferme El Baraka — anti-gaspi volontaire sur la tomate et la courgette
            _product(
                p1.id,
                name="Tomate",
                description="Tomates fraîches de plein champ, cueillies à maturité.",
                category=Category.LEGUMES.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("150.00"),
                stock=Decimal("40.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=72),
                waste_threshold=Decimal("10"),
            ),
            _product(
                p1.id,
                name="Courgette",
                description="Courgettes tendres du potager.",
                category=Category.LEGUMES.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("120.00"),
                stock=Decimal("30.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=55),
                waste_threshold=Decimal("8"),
            ),
            _product(
                p1.id,
                name="Carotte",
                description="Carottes croquantes, idéales pour les soupes.",
                category=Category.LEGUMES.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("100.00"),
                stock=Decimal("60.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=10),
                waste_threshold=Decimal("15"),
            ),
            _product(
                p1.id,
                name="Menthe",
                description="Bouquet de menthe fraîche parfumée.",
                category=Category.AUTRES.value,
                unit_type=UnitType.UNITE.value,
                price_per_unit=Decimal("40.00"),
                stock=Decimal("25.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=6),
                waste_threshold=Decimal("5"),
            ),
            _product(
                p1.id,
                name="Oignon",
                description="Oignons de conservation, récolte de saison.",
                category=Category.LEGUMES.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("90.00"),
                stock=Decimal("80.000"),
                is_fresh=False,
                harvest_date=None,
                waste_threshold=Decimal("20"),
            ),
            # Jardins de la Mitidja
            _product(
                p2.id,
                name="Fraise",
                description="Fraises sucrées et parfumées.",
                category=Category.FRUITS.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("450.00"),
                stock=Decimal("12.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=20),
                waste_threshold=Decimal("3"),
            ),
            _product(
                p2.id,
                name="Orange",
                description="Oranges juteuses à jus.",
                category=Category.FRUITS.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("180.00"),
                stock=Decimal("50.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=60),
                waste_threshold=Decimal("25"),
            ),
            _product(
                p2.id,
                name="Poivron",
                description="Poivrons rouges et verts.",
                category=Category.LEGUMES.value,
                unit_type=UnitType.POIDS.value,
                price_per_unit=Decimal("160.00"),
                stock=Decimal("18.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=30),
                waste_threshold=Decimal("5"),
            ),
            _product(
                p2.id,
                name="Citron",
                description="Citrons frais.",
                category=Category.FRUITS.value,
                unit_type=UnitType.UNITE.value,
                price_per_unit=Decimal("35.00"),
                stock=Decimal("100.000"),
                is_fresh=True,
                harvest_date=now - timedelta(hours=8),
                waste_threshold=Decimal("10"),
            ),
            _product(
                p2.id,
                name="Miel de montagne",
                description="Pot de miel artisanal de Kabylie (500 g).",
                category=Category.AUTRES.value,
                unit_type=UnitType.UNITE.value,
                price_per_unit=Decimal("1200.00"),
                stock=Decimal("15.000"),
                is_fresh=False,
                harvest_date=None,
                waste_threshold=Decimal("0"),
            ),
        ]
        db.add_all(products)
        db.commit()

    print("Base de données peuplée avec succès.")
    print(f"Saisons importées : {report.rows_read} lignes lues, {report.rows_skipped} ignorées.")
    print("Comptes de démonstration :")
    print(f"  Client       : {DEMO_CLIENT['email']} / {DEMO_CLIENT['password']}")
    for producer in DEMO_PRODUCERS:
        print(
            f"  Producteur   : {producer['email']} / {producer['password']} "
            f"({producer['farm_name']})"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Peupler la base PanierLocal.")
    parser.add_argument("--reset", action="store_true", help="Vider la base avant de la recréer")
    args = parser.parse_args()
    seed(reset=args.reset)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
