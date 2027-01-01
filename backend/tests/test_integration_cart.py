"""Integration tests: server-side cart rules, quantity typing and ownership."""

from datetime import UTC, datetime, timedelta

from tests.helpers import product_payload, register_and_get_headers

PRODUCER = {
    "email": "producer@example.dz",
    "role": "producteur",
    "full_name": "Karim Bensaid",
    "farm_name": "Ferme El Baraka",
}
CLIENT = {"email": "client@example.dz", "role": "client", "full_name": "Amina Benali"}
OTHER_CLIENT = {
    "email": "client2@example.dz",
    "role": "client",
    "full_name": "Nadia Haddad",
}


def _recent_harvest() -> str:
    return (datetime.now(UTC) - timedelta(hours=2)).replace(tzinfo=None).isoformat()


def _create_product(client, headers, **overrides):
    payload = product_payload(harvest_date=_recent_harvest())
    payload.update(overrides)
    response = client.post("/api/products", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_cart_requires_client_role(client):
    assert client.get("/api/cart").status_code == 401

    producer = register_and_get_headers(client, **PRODUCER)
    assert client.get("/api/cart", headers=producer).status_code == 403
    assert (
        client.post(
            "/api/cart/items", json={"product_id": 1, "quantity": "1"}, headers=producer
        ).status_code
        == 403
    )


def test_cart_add_merge_update_remove(client):
    producer = register_and_get_headers(client, **PRODUCER)
    client_user = register_and_get_headers(client, **CLIENT)
    product = _create_product(client, producer, price_per_unit="140.00", stock="10")

    empty = client.get("/api/cart", headers=client_user)
    assert empty.status_code == 200
    assert empty.json() == {
        "id": None,
        "items": [],
        "item_count": 0,
        "subtotal": "0.00",
        "total_discount": "0.00",
        "total": "0.00",
    }

    added = client.post(
        "/api/cart/items",
        json={"product_id": product["id"], "quantity": "1.5"},
        headers=client_user,
    )
    assert added.status_code == 201, added.text
    cart = added.json()
    assert cart["item_count"] == 1
    assert cart["subtotal"] == "210.00"
    assert cart["total_discount"] == "0.00"
    assert cart["total"] == "210.00"
    line = cart["items"][0]
    assert line["quantity"] == "1.500"
    assert line["line_subtotal"] == "210.00"
    assert line["line_total"] == "210.00"
    assert line["product"]["id"] == product["id"]
    assert line["product"]["discount_percent"] == 0
    assert line["product"]["final_unit_price"] == "140.00"

    merged = client.post(
        "/api/cart/items",
        json={"product_id": product["id"], "quantity": "1"},
        headers=client_user,
    )
    assert merged.status_code == 201
    assert merged.json()["items"][0]["quantity"] == "2.500"
    assert merged.json()["total"] == "350.00"
    item_id = merged.json()["items"][0]["id"]

    updated = client.patch(
        f"/api/cart/items/{item_id}", json={"quantity": "2"}, headers=client_user
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["items"][0]["quantity"] == "2.000"
    assert updated.json()["total"] == "280.00"

    over_stock = client.patch(
        f"/api/cart/items/{item_id}", json={"quantity": "11"}, headers=client_user
    )
    assert over_stock.status_code == 409
    assert "Stock insuffisant" in over_stock.json()["detail"]

    zero = client.patch(f"/api/cart/items/{item_id}", json={"quantity": "0"}, headers=client_user)
    assert zero.status_code == 422

    removed = client.delete(f"/api/cart/items/{item_id}", headers=client_user)
    assert removed.status_code == 204
    assert removed.content == b""

    after = client.get("/api/cart", headers=client_user).json()
    assert after["items"] == []
    assert after["item_count"] == 0
    assert after["total"] == "0.00"


def test_cart_enforces_quantity_typing_and_product_availability(client):
    producer = register_and_get_headers(client, **PRODUCER)
    client_user = register_and_get_headers(client, **CLIENT)
    unite_product = _create_product(
        client,
        producer,
        name="Miel de jujubier",
        category="autres",
        unit_type="unite",
        stock="5",
        waste_threshold="0",
        is_fresh=False,
        harvest_date=None,
        price_per_unit="1200.00",
    )
    weight_product = _create_product(client, producer, stock="10")

    decimal_for_unite = client.post(
        "/api/cart/items",
        json={"product_id": unite_product["id"], "quantity": "1.5"},
        headers=client_user,
    )
    assert decimal_for_unite.status_code == 422
    assert "entier" in decimal_for_unite.json()["detail"]

    too_precise = client.post(
        "/api/cart/items",
        json={"product_id": weight_product["id"], "quantity": "1.2345"},
        headers=client_user,
    )
    assert too_precise.status_code == 422

    too_much_stock = client.post(
        "/api/cart/items",
        json={"product_id": unite_product["id"], "quantity": "6"},
        headers=client_user,
    )
    assert too_much_stock.status_code == 409

    valid_unite = client.post(
        "/api/cart/items",
        json={"product_id": unite_product["id"], "quantity": "2"},
        headers=client_user,
    )
    assert valid_unite.status_code == 201
    assert valid_unite.json()["items"][0]["quantity"] == "2.000"

    missing = client.post(
        "/api/cart/items", json={"product_id": 99999, "quantity": "1"}, headers=client_user
    )
    assert missing.status_code == 404

    assert (
        client.delete(f"/api/products/{weight_product['id']}", headers=producer).status_code == 204
    )
    inactive = client.post(
        "/api/cart/items",
        json={"product_id": weight_product["id"], "quantity": "1"},
        headers=client_user,
    )
    assert inactive.status_code == 422
    assert "disponible" in inactive.json()["detail"]


def test_cart_is_isolated_per_client(client):
    producer = register_and_get_headers(client, **PRODUCER)
    owner = register_and_get_headers(client, **CLIENT)
    other = register_and_get_headers(client, **OTHER_CLIENT)
    product = _create_product(client, producer)

    added = client.post(
        "/api/cart/items",
        json={"product_id": product["id"], "quantity": "1.5"},
        headers=owner,
    )
    assert added.status_code == 201
    item_id = added.json()["items"][0]["id"]

    other_cart = client.get("/api/cart", headers=other).json()
    assert other_cart["items"] == []
    assert other_cart["id"] is None

    assert (
        client.patch(
            f"/api/cart/items/{item_id}", json={"quantity": "2"}, headers=other
        ).status_code
        == 404
    )
    assert client.delete(f"/api/cart/items/{item_id}", headers=other).status_code == 404
    assert client.get("/api/cart", headers=owner).json()["items"][0]["quantity"] == "1.500"
