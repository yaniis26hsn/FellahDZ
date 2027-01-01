"""Integration tests: seasonality import, calendar endpoint, product badge and filter."""

from sqlalchemy import func, select

from app.models import SeasonalCalendar
from app.services.seasonality import SEASONS_FILE, import_seasonality
from tests.helpers import product_payload, register_and_get_headers

PRODUCER = {
    "email": "producteur@example.dz",
    "role": "producteur",
    "full_name": "Karim Bensaid",
    "farm_name": "Ferme El Baraka",
}


def test_import_is_idempotent_and_exposes_cleaned_calendar(client, db_session):
    first = import_seasonality(db_session, SEASONS_FILE)

    assert first.entries_created > 0
    assert first.entries_updated == 0
    assert first.duplicates_merged >= 2
    assert len(first.rejected) >= 3
    total = db_session.scalar(select(func.count(SeasonalCalendar.id)))

    second = import_seasonality(db_session, SEASONS_FILE)
    assert second.entries_created == 0
    assert second.entries_updated == 0
    assert second.entries_unchanged == total
    assert db_session.scalar(select(func.count(SeasonalCalendar.id))) == total

    response = client.get("/api/seasonality")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == total
    by_name = {entry["normalized_name"]: entry for entry in body["items"]}
    tomatoes = by_name["tomates de campagne"]
    assert tomatoes["months"] == [6, 7, 8, 9]
    assert tomatoes["display_name"] == "Tomates de Campagne"
    assert by_name["miel de jujubier"]["months"] == list(range(1, 13))
    assert "courge" not in by_name
    assert "betterave" not in by_name


def test_catalog_exposes_is_seasonal_and_filters_season_true(client, db_session):
    import_seasonality(db_session, SEASONS_FILE)
    producer = register_and_get_headers(client, **PRODUCER)

    all_year = client.post(
        "/api/products",
        json=product_payload(
            name="Miel de Jujubier",
            category="autres",
            unit_type="unite",
            price_per_unit="1200.00",
            stock="10",
            waste_threshold="0",
            is_fresh=False,
            harvest_date=None,
        ),
        headers=producer,
    )
    assert all_year.status_code == 201, all_year.text
    assert all_year.json()["is_seasonal"] is True

    unknown = client.post(
        "/api/products",
        json=product_payload(name="Produit mystère", category="autres"),
        headers=producer,
    )
    assert unknown.status_code == 201, unknown.text
    assert unknown.json()["is_seasonal"] is False

    catalog = client.get("/api/products").json()
    assert catalog["total"] == 2
    seasonal_by_id = {item["id"]: item["is_seasonal"] for item in catalog["items"]}
    assert seasonal_by_id[all_year.json()["id"]] is True
    assert seasonal_by_id[unknown.json()["id"]] is False

    filtered = client.get("/api/products", params={"season": True}).json()
    assert filtered["total"] == 1
    assert [item["id"] for item in filtered["items"]] == [all_year.json()["id"]]

    assert client.get("/api/products", params={"season": "not-a-bool"}).status_code == 422
