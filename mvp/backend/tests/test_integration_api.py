from datetime import timedelta
from pathlib import Path

from app.database import SessionLocal
from app.models import utcnow
from app.services.seasonality import import_seasons_csv
from tests.conftest import product_payload, register


def iso_hours_ago(hours: int) -> str:
    return (utcnow() - timedelta(hours=hours)).isoformat()


def test_full_multi_producer_order_flow(client):
    p1_headers, _ = register(
        client, "p1@test.dz", role="producteur", full_name="Karim", farm_name="Ferme A"
    )
    p2_headers, _ = register(
        client, "p2@test.dz", role="producteur", full_name="Amina", farm_name="Ferme B"
    )
    c_headers, _ = register(client, "client@test.dz", full_name="Yacine")

    # Produit 1 : tomate au poids, fraîche > 48h, stock > seuil => anti-gaspi -40 %
    r = client.post(
        "/api/products",
        headers=p1_headers,
        json=product_payload(
            name="Tomate",
            harvest_date=iso_hours_ago(72),
            price_per_unit="150.00",
            stock="40",
            waste_threshold="10",
        ),
    )
    assert r.status_code == 201, r.text
    tomate = r.json()
    assert tomate["is_anti_waste"] is True
    assert tomate["discount_percent"] == 40
    assert tomate["final_price"] == "90.00"

    # Produit 2 : miel à l'unité (non frais)
    r = client.post(
        "/api/products",
        headers=p2_headers,
        json=product_payload(
            name="Miel",
            category="autres",
            unit_type="unite",
            price_per_unit="1200.00",
            stock="10",
            is_fresh=False,
            harvest_date=None,
            waste_threshold="0",
        ),
    )
    assert r.status_code == 201, r.text
    miel = r.json()

    # Ajout de 1.5 kg de tomates + 2 pots de miel
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": tomate["id"], "quantity": "1.5"}
    )
    assert r.status_code == 201, r.text
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": miel["id"], "quantity": "2"}
    )
    assert r.status_code == 201, r.text
    cart = r.json()
    assert cart["item_count"] == 2
    assert len(cart["groups"]) == 2
    assert cart["subtotal"] == "2625.00"
    assert cart["discount_total"] == "90.00"
    assert cart["total"] == "2535.00"

    # Validation : 1 commande parente + 2 sous-commandes
    r = client.post("/api/orders", headers=c_headers)
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["reference"] == "CMD-000001"
    assert order["status"] == "en_attente"
    assert order["total_amount"] == "2535.00"
    assert order["total_discount"] == "90.00"
    assert len(order["sub_orders"]) == 2
    by_producer = {sub["producer_name"]: sub for sub in order["sub_orders"]}
    assert by_producer["Karim"]["total"] == "135.00"
    assert by_producer["Karim"]["items"][0]["discount_percent"] == 40
    assert by_producer["Karim"]["items"][0]["quantity"] == "1.500"
    assert by_producer["Amina"]["total"] == "2400.00"

    # Panier vidé et stocks décrémentés
    assert client.get("/api/cart", headers=c_headers).json()["item_count"] == 0
    r = client.get(f"/api/products/{tomate['id']}")
    assert r.json()["stock"] == "38.500"
    r = client.get(f"/api/products/{miel['id']}")
    assert r.json()["stock"] == "8.000"

    # Machine à états : le producteur 2 ne peut pas toucher la sous-commande du producteur 1
    sub_p1 = next(sub for sub in order["sub_orders"] if sub["producer_name"] == "Karim")
    sub_p2 = next(sub for sub in order["sub_orders"] if sub["producer_name"] == "Amina")
    r = client.patch(
        f"/api/suborders/{sub_p1['id']}/status", headers=p2_headers, json={"status": "acceptee"}
    )
    assert r.status_code == 403

    r = client.patch(
        f"/api/suborders/{sub_p1['id']}/status", headers=p1_headers, json={"status": "livree"}
    )
    assert r.status_code == 409

    for status in ["acceptee", "en_preparation", "prete", "livree"]:
        r = client.patch(
            f"/api/suborders/{sub_p1['id']}/status", headers=p1_headers, json={"status": status}
        )
        assert r.status_code == 200, r.text
    assert r.json()["status"] == "livree"
    assert r.json()["next_statuses"] == []

    # Sous-commandes listées côté producteur avec le nom du client
    r = client.get("/api/suborders", headers=p2_headers)
    assert r.status_code == 200
    subs_p2 = r.json()
    assert len(subs_p2) == 1
    assert subs_p2[0]["id"] == sub_p2["id"]
    assert subs_p2[0]["client_name"] == "Yacine"

    # Statut parent dérivé
    r = client.get("/api/orders", headers=c_headers)
    assert r.status_code == 200
    orders = r.json()
    assert len(orders) == 1
    assert orders[0]["status"] == "en_cours"


def test_auth_roles_and_ownership(client):
    # Route protégée sans token
    assert client.get("/api/cart").status_code == 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    )

    p1_headers, _ = register(client, "p1@test.dz", role="producteur", farm_name="Ferme A")
    p2_headers, _ = register(client, "p2@test.dz", role="producteur", farm_name="Ferme B")
    c_headers, _ = register(client, "client@test.dz")

    # Email déjà utilisé
    r = client.post(
        "/api/auth/register",
        json={"email": "client@test.dz", "password": "Password123!", "full_name": "Doublon"},
    )
    assert r.status_code == 409

    # Mauvais mot de passe
    r = client.post(
        "/api/auth/login", json={"email": "client@test.dz", "password": "WrongPassword!"}
    )
    assert r.status_code == 401

    # Un client ne peut pas créer de produit ; un producteur ne peut pas utiliser le panier
    payload = product_payload()
    assert client.post("/api/products", headers=c_headers, json=payload).status_code == 403
    assert client.get("/api/cart", headers=p1_headers).status_code == 403

    # Producteur 2 ne peut pas modifier/supprimer le produit du producteur 1
    created = client.post("/api/products", headers=p1_headers, json=payload)
    assert created.status_code == 201
    product_id = created.json()["id"]
    r = client.put(f"/api/products/{product_id}", headers=p2_headers, json=payload)
    assert r.status_code == 403
    r = client.delete(f"/api/products/{product_id}", headers=p2_headers)
    assert r.status_code == 403

    # Suppression logique par le propriétaire
    r = client.delete(f"/api/products/{product_id}", headers=p1_headers)
    assert r.status_code == 204
    assert client.get("/api/products").json() == []
    assert len(client.get("/api/products/mine", headers=p1_headers).json()) == 1

    # Un client n'accède qu'à ses propres commandes
    other_headers, _ = register(client, "other@test.dz")
    r = client.post("/api/cart/items", headers=c_headers, json={"product_id": 9999, "quantity": 1})
    assert r.status_code == 404
    assert client.post("/api/orders", headers=c_headers).status_code == 422
    assert client.get("/api/orders", headers=other_headers).json() == []


def test_quantity_typology_validation_and_stock_conflicts(client):
    p_headers, _ = register(client, "p1@test.dz", role="producteur", farm_name="Ferme A")
    c_headers, _ = register(client, "c@test.dz")

    unit = client.post(
        "/api/products",
        headers=p_headers,
        json=product_payload(
            name="Menthe",
            unit_type="unite",
            price_per_unit="40",
            stock="5",
            is_fresh=False,
            harvest_date=None,
        ),
    ).json()
    weight = client.post(
        "/api/products",
        headers=p_headers,
        json=product_payload(
            name="Carotte", stock="10", price_per_unit="100", harvest_date=iso_hours_ago(2)
        ),
    ).json()

    # Quantité décimale refusée pour un produit à l'unité
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": unit["id"], "quantity": "1.5"}
    )
    assert r.status_code == 422
    assert "entier" in r.json()["detail"]

    # Quantité décimale acceptée au poids
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": weight["id"], "quantity": "1.5"}
    )
    assert r.status_code == 201, r.text

    # Quantité nulle refusée par le schéma
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": weight["id"], "quantity": "0"}
    )
    assert r.status_code == 422

    # Cumul au-delà du stock => 409
    r = client.post(
        "/api/cart/items", headers=c_headers, json={"product_id": weight["id"], "quantity": "9"}
    )
    assert r.status_code == 409
    assert "Stock insuffisant" in r.json()["detail"]

    # Mise à jour d'une ligne de panier
    cart = client.get("/api/cart", headers=c_headers).json()
    item_id = cart["groups"][0]["lines"][0]["item_id"]
    r = client.patch(f"/api/cart/items/{item_id}", headers=c_headers, json={"quantity": "2.25"})
    assert r.status_code == 200
    assert r.json()["total"] == "225.00"

    # Un autre client ne peut pas modifier cette ligne
    other_headers, _ = register(client, "other@test.dz")
    assert (
        client.patch(
            f"/api/cart/items/{item_id}", headers=other_headers, json={"quantity": "1"}
        ).status_code
        == 404
    )

    # Suppression de la ligne
    r = client.delete(f"/api/cart/items/{item_id}", headers=c_headers)
    assert r.status_code == 200
    assert r.json()["item_count"] == 0


def test_validation_and_error_cases(client):
    p_headers, _ = register(client, "p1@test.dz", role="producteur", farm_name="Ferme A")

    # Produit frais sans date de récolte => 422
    r = client.post(
        "/api/products",
        headers=p_headers,
        json=product_payload(is_fresh=True, harvest_date=None),
    )
    assert r.status_code == 422

    # Stock décimal pour un produit à l'unité => 422
    r = client.post(
        "/api/products",
        headers=p_headers,
        json=product_payload(unit_type="unite", stock="3.5", is_fresh=False, harvest_date=None),
    )
    assert r.status_code == 422

    # Producteur sans nom d'exploitation => 422
    r = client.post(
        "/api/auth/register",
        json={
            "email": "nofarm@test.dz",
            "password": "Password123!",
            "full_name": "Sans Ferme",
            "role": "producteur",
        },
    )
    assert r.status_code == 422

    # Produit inexistant => 404
    assert client.get("/api/products/999").status_code == 404

    # Health check
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/api/health").json()["status"] == "ok"


def test_seasonality_badge_and_filter(client, tmp_path: Path):
    p_headers, _ = register(client, "p1@test.dz", role="producteur", farm_name="Ferme A")
    client.post("/api/products", headers=p_headers, json=product_payload(name="Tomate"))
    client.post(
        "/api/products",
        headers=p_headers,
        json=product_payload(
            name="Miel",
            category="autres",
            unit_type="unite",
            is_fresh=False,
            harvest_date=None,
            stock="5",
        ),
    )

    current_month = utcnow().month
    csv_file = tmp_path / "saisons.csv"
    csv_file.write_text(
        f'produit,mois\n"  TOMATE ","{current_month}"\n"Miel","{(current_month % 12) + 1}"\n',
        encoding="utf-8",
    )
    with SessionLocal() as db:
        report = import_seasons_csv(db, csv_file)
    assert report.entries_created == 2

    products = client.get("/api/products").json()
    by_name = {p["name"]: p for p in products}
    assert by_name["Tomate"]["is_in_season"] is True
    assert by_name["Tomate"]["season_months"] == [current_month]
    assert by_name["Miel"]["is_in_season"] is False

    in_season = client.get("/api/products", params={"season": "true"}).json()
    assert [p["name"] for p in in_season] == ["Tomate"]

    seasonality = client.get("/api/seasonality").json()
    assert {entry["normalized_name"] for entry in seasonality} == {"tomate", "miel"}
    assert next(e for e in seasonality if e["normalized_name"] == "tomate")["in_season"] is True
