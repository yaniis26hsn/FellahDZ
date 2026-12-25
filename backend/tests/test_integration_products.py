"""Integration tests: health, catalog, product CRUD, ownership and CORS."""

import pytest

from tests.helpers import product_payload, register_and_get_headers

PRODUCER_ONE = {
    "email": "producteur1@example.dz",
    "role": "producteur",
    "full_name": "Karim Bensaid",
    "farm_name": "Ferme El Baraka",
}
PRODUCER_TWO = {
    "email": "producteur2@example.dz",
    "role": "producteur",
    "full_name": "Yasmine Saidi",
    "farm_name": "Jardins de la Mitidja",
}
CLIENT = {"email": "client@example.dz", "role": "client", "full_name": "Amina Benali"}


@pytest.fixture()
def producer_one(client):
    return register_and_get_headers(client, **PRODUCER_ONE)


@pytest.fixture()
def producer_two(client):
    return register_and_get_headers(client, **PRODUCER_TWO)


@pytest.fixture()
def client_user(client):
    return register_and_get_headers(client, **CLIENT)


def _create_product(client, headers, **overrides):
    response = client.post("/api/products", json=product_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_health_endpoints_do_not_require_authentication(client):
    for path in ("/health", "/api/health"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_producer_creates_product_and_public_catalog_exposes_it(client, producer_one):
    created = _create_product(client, producer_one)

    assert created["name"] == "Tomates de campagne"
    assert created["price_per_unit"] == "140.00"
    assert created["stock"] == "60.500"
    assert created["waste_threshold"] == "10.000"
    assert created["producer_id"] > 0
    assert created["producer_name"] == "Karim Bensaid"
    assert created["farm_name"] == "Ferme El Baraka"
    assert created["is_active"] is True
    assert created["harvest_date"] == "2026-12-24T08:00:00"

    listing = client.get("/api/products")
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] == 1
    assert body["limit"] == 50
    assert body["offset"] == 0
    assert [item["id"] for item in body["items"]] == [created["id"]]
    assert body["items"][0]["producer_name"] == "Karim Bensaid"

    detail = client.get(f"/api/products/{created['id']}")
    assert detail.status_code == 200
    assert detail.json() == created


def test_product_creation_requires_producer_role(client, client_user):
    unauthenticated = client.post("/api/products", json=product_payload())
    assert unauthenticated.status_code == 401

    forbidden = client.post("/api/products", json=product_payload(), headers=client_user)
    assert forbidden.status_code == 403
    assert forbidden.json()["detail"] == "Accès interdit pour votre rôle."


def test_unite_product_rejects_decimal_stock(client, producer_one):
    response = client.post(
        "/api/products",
        json=product_payload(name="Miel de jujubier", unit_type="unite", stock="1.5"),
        headers=producer_one,
    )

    assert response.status_code == 422
    assert "nombres entiers" in response.text


def test_public_catalog_filters_and_pagination(client, producer_one, producer_two):
    tomato_100 = _create_product(
        client,
        producer_one,
        name="Tomates 100% bio",
        description="Tomates de plein champ",
        category="legumes",
        price_per_unit="150.00",
    )
    _create_product(
        client,
        producer_one,
        name="Miel de jujubier",
        description="Pot de 500 g",
        category="autres",
        unit_type="unite",
        stock="24",
        waste_threshold="2",
        is_fresh=False,
        harvest_date=None,
        price_per_unit="1200.00",
    )
    orange = _create_product(
        client,
        producer_two,
        name="Oranges de Blida",
        description="Oranges juteuses",
        category="fruits",
        price_per_unit="160.00",
        stock="90",
    )
    _create_product(
        client,
        producer_two,
        name="Tomates cerises",
        description="Petites tomates sucrées",
        category="fruits",
        price_per_unit="200.00",
    )
    inactive = _create_product(client, producer_one, name="Ancien produit", category="legumes")
    assert client.delete(f"/api/products/{inactive['id']}", headers=producer_one).status_code == 204

    search = client.get("/api/products", params={"q": "100%"}).json()
    assert search["total"] == 1
    assert search["items"][0]["name"] == tomato_100["name"]

    search_case_insensitive = client.get("/api/products", params={"q": "  TOMATES "}).json()
    assert search_case_insensitive["total"] == 2
    assert {item["name"] for item in search_case_insensitive["items"]} == {
        "Tomates 100% bio",
        "Tomates cerises",
    }

    by_description = client.get("/api/products", params={"q": "juteuses"}).json()
    assert [item["id"] for item in by_description["items"]] == [orange["id"]]

    fruits = client.get("/api/products", params={"category": "fruits"}).json()
    assert {item["name"] for item in fruits["items"]} == {"Oranges de Blida", "Tomates cerises"}

    by_producer = client.get("/api/products", params={"producer_id": orange["producer_id"]}).json()
    assert {item["name"] for item in by_producer["items"]} == {
        "Oranges de Blida",
        "Tomates cerises",
    }

    combined = client.get(
        "/api/products", params={"producer_id": tomato_100["producer_id"], "category": "legumes"}
    ).json()
    assert [item["id"] for item in combined["items"]] == [tomato_100["id"]]

    page = client.get("/api/products", params={"limit": 2, "offset": 1}).json()
    assert page["total"] == 4
    assert page["limit"] == 2
    assert page["offset"] == 1
    assert len(page["items"]) == 2

    assert client.get("/api/products", params={"category": "inconnue"}).status_code == 422
    assert client.get("/api/products", params={"limit": 500}).status_code == 422


def test_producer_can_only_update_own_products(client, producer_one, producer_two, client_user):
    product = _create_product(client, producer_one)
    product_id = product["id"]

    other_patch = client.patch(
        f"/api/products/{product_id}", json={"price_per_unit": "99.00"}, headers=producer_two
    )
    assert other_patch.status_code == 404
    assert other_patch.json()["detail"] == "Produit introuvable."

    other_delete = client.delete(f"/api/products/{product_id}", headers=producer_two)
    assert other_delete.status_code == 404

    still_there = client.get(f"/api/products/{product_id}").json()
    assert still_there["price_per_unit"] == "140.00"

    client_patch = client.patch(
        f"/api/products/{product_id}", json={"price_per_unit": "99.00"}, headers=client_user
    )
    assert client_patch.status_code == 403

    own_patch = client.patch(
        f"/api/products/{product_id}",
        json={"price_per_unit": "99.5", "name": "Tomates anciennes", "stock": "12.5"},
        headers=producer_one,
    )
    assert own_patch.status_code == 200, own_patch.text
    updated = own_patch.json()
    assert updated["price_per_unit"] == "99.50"
    assert updated["stock"] == "12.500"
    assert updated["name"] == "Tomates anciennes"
    assert updated["producer_id"] == product["producer_id"]

    empty_patch = client.patch(f"/api/products/{product_id}", json={}, headers=producer_one)
    assert empty_patch.status_code == 422
    assert empty_patch.json()["detail"] == "Aucune modification fournie."

    null_patch = client.patch(
        f"/api/products/{product_id}", json={"price_per_unit": None}, headers=producer_one
    )
    assert null_patch.status_code == 422

    invalid_unite = client.patch(
        f"/api/products/{product_id}",
        json={"unit_type": "unite"},
        headers=producer_one,
    )
    assert invalid_unite.status_code == 422
    assert "nombres entiers" in invalid_unite.text

    valid_unite = client.patch(
        f"/api/products/{product_id}",
        json={"unit_type": "unite", "stock": "12"},
        headers=producer_one,
    )
    assert valid_unite.status_code == 200
    assert valid_unite.json()["unit_type"] == "unite"

    missing = client.patch("/api/products/99999", json={"name": "Ghost"}, headers=producer_one)
    assert missing.status_code == 404


def test_deactivate_is_soft_delete_and_owner_keeps_visibility(client, producer_one, producer_two):
    product = _create_product(client, producer_one)
    product_id = product["id"]

    deleted = client.delete(f"/api/products/{product_id}", headers=producer_one)
    assert deleted.status_code == 204
    assert deleted.content == b""

    assert client.get(f"/api/products/{product_id}").status_code == 404
    assert client.get("/api/products").json()["total"] == 0

    mine_one = client.get("/api/products/mine", headers=producer_one)
    assert mine_one.status_code == 200
    assert mine_one.json()["total"] == 1
    assert mine_one.json()["items"][0]["is_active"] is False

    mine_two = client.get("/api/products/mine", headers=producer_two)
    assert mine_two.status_code == 200
    assert mine_two.json()["total"] == 0
    assert mine_two.json()["items"] == []

    second_delete = client.delete(f"/api/products/{product_id}", headers=producer_one)
    assert second_delete.status_code == 204

    reactivated = client.patch(
        f"/api/products/{product_id}", json={"is_active": True}, headers=producer_one
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["is_active"] is True
    assert client.get(f"/api/products/{product_id}").status_code == 200


def test_protected_product_routes_and_invalid_ids(client, client_user):
    assert client.get("/api/products/mine").status_code == 401
    assert client.get("/api/products/mine", headers=client_user).status_code == 403

    assert client.get("/api/products/0").status_code == 422
    assert client.get("/api/products/99999").status_code == 404

    assert (
        client.patch("/api/products/1", json={"name": "Ghost"}, headers=client_user).status_code
        == 403
    )
    assert client.delete("/api/products/1", headers=client_user).status_code == 403


def test_cors_allows_only_configured_origins(client):
    allowed = client.options(
        "/api/products",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    denied = client.options(
        "/api/products",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert denied.headers.get("access-control-allow-origin") is None
