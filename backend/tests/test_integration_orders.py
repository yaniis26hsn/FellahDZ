"""Integration tests: atomic multi-producer checkout and sub-order state machine."""

import re
from datetime import UTC, datetime, timedelta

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
OTHER_CLIENT = {
    "email": "client2@example.dz",
    "role": "client",
    "full_name": "Nadia Haddad",
}


def _hours_ago(hours: int) -> str:
    return (
        (datetime.now(UTC) - timedelta(hours=hours))
        .replace(tzinfo=None)
        .isoformat(timespec="seconds")
    )


def _create_product(client, headers, **overrides):
    response = client.post("/api/products", json=product_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _add(client, headers, product_id, quantity):
    response = client.post(
        "/api/cart/items",
        json={"product_id": product_id, "quantity": quantity},
        headers=headers,
    )
    assert response.status_code == 201, response.text


def _setup_multi_producer_checkout(client):
    producer_one = register_and_get_headers(client, **PRODUCER_ONE)
    producer_two = register_and_get_headers(client, **PRODUCER_TWO)
    client_user = register_and_get_headers(client, **CLIENT)
    tomatoes = _create_product(
        client,
        producer_one,
        name="Tomates de campagne",
        category="legumes",
        unit_type="poids",
        price_per_unit="140.00",
        stock="60.5",
        is_fresh=True,
        harvest_date=_hours_ago(72),
        waste_threshold="10",
    )
    honey = _create_product(
        client,
        producer_two,
        name="Miel de jujubier",
        category="autres",
        unit_type="unite",
        price_per_unit="1200.00",
        stock="24",
        is_fresh=False,
        harvest_date=None,
        waste_threshold="0",
    )
    _add(client, client_user, tomatoes["id"], "1.5")
    _add(client, client_user, honey["id"], "2")
    return producer_one, producer_two, client_user, tomatoes, honey


def _suborder_for(order, producer_id):
    return next(sub for sub in order["sub_orders"] if sub["producer_id"] == producer_id)


def test_checkout_splits_multi_producer_cart_with_price_snapshots(client):
    producer_one, producer_two, client_user, tomatoes, honey = _setup_multi_producer_checkout(
        client
    )

    cart_before = client.get("/api/cart", headers=client_user).json()
    assert cart_before["total"] == "2526.00"
    assert cart_before["total_discount"] == "84.00"
    tomato_line = next(
        line for line in cart_before["items"] if line["product"]["id"] == tomatoes["id"]
    )
    assert tomato_line["product"]["discount_percent"] == 40
    assert tomato_line["product"]["final_unit_price"] == "84.00"
    assert tomato_line["line_total"] == "126.00"

    response = client.post("/api/orders", headers=client_user)
    assert response.status_code == 201, response.text
    order = response.json()

    assert re.fullmatch(r"CMD-\d{6}", order["reference"])
    assert order["status"] == "en_attente"
    assert order["total_amount"] == "2526.00"
    assert order["total_discount"] == "84.00"
    assert order["client_id"] > 0
    assert len(order["sub_orders"]) == 2
    assert {sub["status"] for sub in order["sub_orders"]} == {"en_attente"}

    tomato_sub = _suborder_for(order, tomatoes["producer_id"])
    assert tomato_sub["producer_name"] == "Karim Bensaid"
    assert tomato_sub["farm_name"] == "Ferme El Baraka"
    assert tomato_sub["client_name"] == "Amina Benali"
    assert tomato_sub["order_reference"] == order["reference"]
    assert tomato_sub["subtotal"] == "210.00"
    assert tomato_sub["total_discount"] == "84.00"
    assert tomato_sub["total"] == "126.00"
    tomato_item = tomato_sub["items"][0]
    assert tomato_item["product_name"] == "Tomates de campagne"
    assert tomato_item["unit_type"] == "poids"
    assert tomato_item["quantity"] == "1.500"
    assert tomato_item["unit_price"] == "140.00"
    assert tomato_item["discount_percent"] == 40
    assert tomato_item["final_unit_price"] == "84.00"
    assert tomato_item["line_total"] == "126.00"

    honey_sub = _suborder_for(order, honey["producer_id"])
    assert honey_sub["total"] == "2400.00"
    assert honey_sub["total_discount"] == "0.00"
    honey_item = honey_sub["items"][0]
    assert honey_item["discount_percent"] == 0
    assert honey_item["final_unit_price"] == "1200.00"
    assert honey_item["line_total"] == "2400.00"

    assert client.get(f"/api/products/{tomatoes['id']}").json()["stock"] == "59.000"
    assert client.get(f"/api/products/{honey['id']}").json()["stock"] == "22.000"
    assert client.get("/api/cart", headers=client_user).json()["items"] == []

    listing = client.get("/api/orders", headers=client_user)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0] == order

    detail = client.get(f"/api/orders/{order['id']}", headers=client_user)
    assert detail.status_code == 200
    assert detail.json() == order

    empty_checkout = client.post("/api/orders", headers=client_user)
    assert empty_checkout.status_code == 422
    assert empty_checkout.json()["detail"] == "Votre panier est vide."


def test_checkout_rolls_back_on_insufficient_stock(client):
    producer_one = register_and_get_headers(client, **PRODUCER_ONE)
    producer_two = register_and_get_headers(client, **PRODUCER_TWO)
    client_user = register_and_get_headers(client, **CLIENT)
    tomatoes = _create_product(
        client, producer_one, name="Tomates", stock="2.000", waste_threshold="0"
    )
    honey = _create_product(
        client,
        producer_two,
        name="Miel",
        category="autres",
        unit_type="unite",
        stock="5",
        waste_threshold="0",
        is_fresh=False,
        harvest_date=None,
    )
    _add(client, client_user, tomatoes["id"], "1.5")
    _add(client, client_user, honey["id"], "2")

    update = client.patch(
        f"/api/products/{tomatoes['id']}", json={"stock": "1"}, headers=producer_one
    )
    assert update.status_code == 200

    response = client.post("/api/orders", headers=client_user)
    assert response.status_code == 409
    assert "Stock insuffisant" in response.json()["detail"]
    assert "Tomates" in response.json()["detail"]

    assert client.get("/api/orders", headers=client_user).json()["total"] == 0
    cart = client.get("/api/cart", headers=client_user).json()
    assert cart["item_count"] == 2
    assert client.get(f"/api/products/{tomatoes['id']}").json()["stock"] == "1.000"
    assert client.get(f"/api/products/{honey['id']}").json()["stock"] == "5.000"


def test_checkout_rejects_inactive_product_and_keeps_cart(client):
    producer = register_and_get_headers(client, **PRODUCER_ONE)
    client_user = register_and_get_headers(client, **CLIENT)
    product = _create_product(client, producer, name="Poivrons")
    _add(client, client_user, product["id"], "1")

    assert client.delete(f"/api/products/{product['id']}", headers=producer).status_code == 204
    response = client.post("/api/orders", headers=client_user)
    assert response.status_code == 422
    assert "disponible" in response.json()["detail"]

    assert client.get("/api/orders", headers=client_user).json()["total"] == 0
    assert client.get("/api/cart", headers=client_user).json()["item_count"] == 1


def test_order_and_suborder_access_control(client):
    producer_one, producer_two, client_user, tomatoes, _ = _setup_multi_producer_checkout(client)
    order = client.post("/api/orders", headers=client_user).json()
    other_client = register_and_get_headers(client, **OTHER_CLIENT)

    assert client.get("/api/orders").status_code == 401
    assert client.post("/api/orders", headers=producer_one).status_code == 403
    assert client.get("/api/orders", headers=producer_one).status_code == 403

    other_list = client.get("/api/orders", headers=other_client)
    assert other_list.status_code == 200
    assert other_list.json()["total"] == 0
    other_detail = client.get(f"/api/orders/{order['id']}", headers=other_client)
    assert other_detail.status_code == 404

    assert client.get("/api/suborders", headers=client_user).status_code == 403
    assert (
        client.patch(
            f"/api/suborders/{order['sub_orders'][0]['id']}/status",
            json={"status": "acceptee"},
            headers=client_user,
        ).status_code
        == 403
    )

    producer_list = client.get("/api/suborders", headers=producer_one)
    assert producer_list.status_code == 200
    assert producer_list.json()["total"] == 1
    assert producer_list.json()["items"][0]["producer_id"] == tomatoes["producer_id"]

    other_producer = client.get("/api/suborders", headers=producer_two)
    assert other_producer.status_code == 200
    assert other_producer.json()["total"] == 1
    assert other_producer.json()["items"][0]["producer_id"] != tomatoes["producer_id"]

    tomato_sub = _suborder_for(order, tomatoes["producer_id"])
    foreign_transition = client.patch(
        f"/api/suborders/{tomato_sub['id']}/status",
        json={"status": "acceptee"},
        headers=producer_two,
    )
    assert foreign_transition.status_code == 404
    assert foreign_transition.json()["detail"] == "Sous-commande introuvable."


def test_suborder_state_machine_and_derived_parent_status(client):
    producer_one, producer_two, client_user, tomatoes, honey = _setup_multi_producer_checkout(
        client
    )
    order = client.post("/api/orders", headers=client_user).json()
    tomato_sub = _suborder_for(order, tomatoes["producer_id"])
    honey_sub = _suborder_for(order, honey["producer_id"])

    def transition(headers, sub_id, status):
        return client.patch(
            f"/api/suborders/{sub_id}/status", json={"status": status}, headers=headers
        )

    accepted = transition(producer_one, tomato_sub["id"], "acceptee")
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "acceptee"

    derived = client.get(f"/api/orders/{order['id']}", headers=client_user).json()
    assert derived["status"] == "en_cours"

    forbidden = transition(producer_one, tomato_sub["id"], "livree")
    assert forbidden.status_code == 409
    assert "Transition de statut interdite" in forbidden.json()["detail"]

    for next_status in ("en_preparation", "prete", "livree"):
        moved = transition(producer_one, tomato_sub["id"], next_status)
        assert moved.status_code == 200, moved.text
        assert moved.json()["status"] == next_status

    terminal = transition(producer_one, tomato_sub["id"], "refusee")
    assert terminal.status_code == 409

    still_in_progress = client.get(f"/api/orders/{order['id']}", headers=client_user).json()
    assert still_in_progress["status"] == "en_cours"

    for next_status in ("acceptee", "en_preparation", "prete", "livree"):
        moved = transition(producer_two, honey_sub["id"], next_status)
        assert moved.status_code == 200, moved.text

    delivered = client.get(f"/api/orders/{order['id']}", headers=client_user).json()
    assert delivered["status"] == "livree"
    assert {sub["status"] for sub in delivered["sub_orders"]} == {"livree"}

    filtered = client.get("/api/suborders", params={"status": "livree"}, headers=producer_one)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    empty_filter = client.get(
        "/api/suborders", params={"status": "en_attente"}, headers=producer_one
    )
    assert empty_filter.json()["total"] == 0

    assert transition(producer_one, tomato_sub["id"], "statut_inconnu").status_code == 422
    assert transition(producer_one, 99999, "acceptee").status_code == 404


def test_refused_suborder_derives_refused_parent(client):
    producer = register_and_get_headers(client, **PRODUCER_ONE)
    client_user = register_and_get_headers(client, **CLIENT)
    honey = _create_product(
        client,
        producer,
        name="Miel de jujubier",
        category="autres",
        unit_type="unite",
        price_per_unit="1200.00",
        stock="10",
        is_fresh=False,
        harvest_date=None,
        waste_threshold="0",
    )
    _add(client, client_user, honey["id"], "1")

    order = client.post("/api/orders", headers=client_user).json()
    sub_order = order["sub_orders"][0]
    refused = client.patch(
        f"/api/suborders/{sub_order['id']}/status",
        json={"status": "refusee"},
        headers=producer,
    )
    assert refused.status_code == 200
    assert refused.json()["status"] == "refusee"
    assert (
        client.get(f"/api/orders/{order['id']}", headers=client_user).json()["status"] == "refusee"
    )
