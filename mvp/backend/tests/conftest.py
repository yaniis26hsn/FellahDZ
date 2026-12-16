import os
import tempfile
from pathlib import Path

TEST_DB = Path(tempfile.gettempdir()) / "panierlocal_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-with-32-bytes-min"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client


def register(
    client: TestClient,
    email: str,
    *,
    password: str = "Password123!",
    role: str = "client",
    full_name: str = "Utilisateur Test",
    farm_name: str | None = None,
) -> tuple[dict[str, str], dict]:
    payload = {
        "email": email,
        "password": password,
        "full_name": full_name,
        "role": role,
    }
    if farm_name is not None:
        payload["farm_name"] = farm_name
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    data = response.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]


def product_payload(**overrides) -> dict:
    payload = {
        "name": "Tomate",
        "description": "Produit de test",
        "category": "legumes",
        "unit_type": "poids",
        "price_per_unit": 150,
        "stock": 40,
        "is_fresh": True,
        "harvest_date": "2020-01-01T00:00:00",
        "waste_threshold": 10,
    }
    payload.update(overrides)
    return payload
