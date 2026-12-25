"""Integration tests: auth endpoints, RBAC basics and token handling."""

from sqlalchemy import select

from app.models import User
from app.security import verify_password
from app.services.auth import INVALID_CREDENTIALS_MESSAGE
from tests.helpers import auth_headers, register_user

CLIENT = {
    "email": "amina@example.dz",
    "password": "Password123!",
    "full_name": "Amina Benali",
    "role": "client",
}


def test_register_client_returns_token_and_profile(client):
    response = register_user(client, **CLIENT)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == CLIENT["email"]
    assert body["user"]["role"] == "client"
    assert body["user"]["farm_name"] is None
    assert "hashed_password" not in body["user"]

    me = client.get("/api/auth/me", headers=auth_headers(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == CLIENT["email"]
    assert me.json()["full_name"] == "Amina Benali"


def test_register_producer_requires_farm_name(client):
    payload = {
        "email": "karim@example.dz",
        "password": "Prod123!",
        "full_name": "Karim Bensaid",
        "role": "producteur",
    }

    missing = client.post("/api/auth/register", json=payload)
    assert missing.status_code == 422

    blank = client.post("/api/auth/register", json={**payload, "farm_name": "   "})
    assert blank.status_code == 422

    created = client.post("/api/auth/register", json={**payload, "farm_name": "Ferme El Baraka"})
    assert created.status_code == 201, created.text
    assert created.json()["user"]["role"] == "producteur"
    assert created.json()["user"]["farm_name"] == "Ferme El Baraka"


def test_register_duplicate_email_is_case_insensitive_conflict(client):
    first = register_user(client, **CLIENT)
    assert first.status_code == 201

    duplicate = register_user(client, **{**CLIENT, "email": "AMINA@Example.DZ"})

    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Un compte existe déjà avec cet email."


def test_login_success_and_failure_use_same_error_message(client):
    register_user(client, **CLIENT)

    wrong_password = client.post(
        "/api/auth/login", json={"email": CLIENT["email"], "password": "Wrong123!"}
    )
    assert wrong_password.status_code == 401
    assert wrong_password.json()["detail"] == INVALID_CREDENTIALS_MESSAGE
    assert wrong_password.headers.get("www-authenticate") == "Bearer"

    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@example.dz", "password": "Password123!"}
    )
    assert unknown_email.status_code == 401
    assert unknown_email.json()["detail"] == INVALID_CREDENTIALS_MESSAGE

    success = client.post(
        "/api/auth/login", json={"email": " AMINA@example.dz ", "password": "Password123!"}
    )
    assert success.status_code == 200
    token = success.json()["access_token"]
    me = client.get("/api/auth/me", headers=auth_headers(token))
    assert me.status_code == 200
    assert me.json()["email"] == CLIENT["email"]


def test_me_requires_a_valid_bearer_token(client):
    missing = client.get("/api/auth/me")
    assert missing.status_code == 401
    assert missing.json()["detail"] == "Authentification requise."
    assert missing.headers.get("www-authenticate") == "Bearer"

    malformed = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert malformed.status_code == 401
    assert malformed.json()["detail"] == "Jeton d'authentification invalide ou expiré."

    wrong_scheme = client.get("/api/auth/me", headers={"Authorization": "Basic abc"})
    assert wrong_scheme.status_code == 401


def test_register_validation_errors(client):
    invalid_email = register_user(client, **{**CLIENT, "email": "not-an-email"})
    assert invalid_email.status_code == 422

    short_password = register_user(client, **{**CLIENT, "password": "short"})
    assert short_password.status_code == 422

    invalid_role = register_user(client, **{**CLIENT, "role": "admin"})
    assert invalid_role.status_code == 422


def test_password_is_hashed_in_database(client, db_session):
    register_user(client, **CLIENT)

    user = db_session.scalar(select(User).where(User.email == CLIENT["email"]))
    assert user is not None
    assert user.hashed_password != CLIENT["password"]
    assert user.hashed_password.startswith("$2")
    assert verify_password(CLIENT["password"], user.hashed_password)
