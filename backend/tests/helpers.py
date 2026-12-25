"""Shared helpers for integration tests."""

from fastapi.testclient import TestClient

DEFAULT_PASSWORD = "Password123!"
PRODUCER_PASSWORD = "Prod123!"


def register_user(
    client: TestClient,
    *,
    email: str,
    password: str = DEFAULT_PASSWORD,
    full_name: str = "Amina Benali",
    role: str = "client",
    farm_name: str | None = None,
):
    payload: dict[str, str] = {
        "email": email,
        "password": password,
        "full_name": full_name,
        "role": role,
    }
    if farm_name is not None:
        payload["farm_name"] = farm_name
    return client.post("/api/auth/register", json=payload)


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_and_get_headers(
    client: TestClient,
    *,
    email: str,
    role: str = "client",
    full_name: str = "Amina Benali",
    farm_name: str | None = None,
) -> dict[str, str]:
    password = PRODUCER_PASSWORD if role == "producteur" else DEFAULT_PASSWORD
    response = register_user(
        client,
        email=email,
        password=password,
        full_name=full_name,
        role=role,
        farm_name=farm_name,
    )
    assert response.status_code == 201, response.text
    return auth_headers(response.json()["access_token"])


def product_payload(**overrides) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": "Tomates de campagne",
        "description": "Tomates fraîches du champ.",
        "category": "legumes",
        "unit_type": "poids",
        "price_per_unit": "140.00",
        "stock": "60.5",
        "is_fresh": True,
        "harvest_date": "2026-12-24T08:00:00",
        "waste_threshold": "10",
    }
    payload.update(overrides)
    return payload
