"""Integration tests: seed script idempotency and demo accounts."""

from sqlalchemy import func, select

from app.enums import Role
from app.models import Product, User
from app.scripts.seed import DEMO_PASSWORD_CLIENT, DEMO_PASSWORD_PRODUCER, seed_database


def test_seed_is_idempotent_and_creates_demo_data(db_session):
    first = seed_database(db_session)

    assert first == {
        "users_created": 3,
        "users_updated": 0,
        "products_created": 8,
        "products_updated": 0,
    }
    assert db_session.scalar(select(func.count(User.id))) == 3
    assert db_session.scalar(select(func.count(Product.id))) == 8

    second = seed_database(db_session)

    assert second["users_created"] == 0
    assert second["users_updated"] == 3
    assert second["products_created"] == 0
    assert second["products_updated"] == 8
    assert db_session.scalar(select(func.count(User.id))) == 3
    assert db_session.scalar(select(func.count(Product.id))) == 8

    producers = db_session.scalars(select(User).where(User.role == Role.PRODUCTEUR)).all()
    assert {producer.farm_name for producer in producers} == {
        "Ferme El Baraka",
        "Jardins de la Mitidja",
    }
    unit_products = db_session.scalars(select(Product).where(Product.unit_type == "unite")).all()
    assert len(unit_products) == 2
    assert all(product.stock == product.stock.to_integral_value() for product in unit_products)


def test_seeded_demo_accounts_can_log_in(client, db_session):
    seed_database(db_session)

    for email, password, role in (
        ("client@panierlocal.dz", DEMO_PASSWORD_CLIENT, "client"),
        ("producteur@panierlocal.dz", DEMO_PASSWORD_PRODUCER, "producteur"),
        ("producteur2@panierlocal.dz", DEMO_PASSWORD_PRODUCER, "producteur"),
    ):
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        assert response.json()["user"]["role"] == role

    catalog = client.get("/api/products").json()
    assert catalog["total"] == 8
    assert {item["unit_type"] for item in catalog["items"]} == {"unite", "poids"}
    assert all(item["producer_name"] and item["farm_name"] for item in catalog["items"])
