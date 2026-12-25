"""Unit tests for password hashing and JWT helpers (no database)."""

from datetime import timedelta

import jwt
import pytest

from app.enums import Role
from app.security import create_access_token, decode_access_token, hash_password, verify_password
from app.services.errors import AuthenticationError


def test_hash_password_produces_verifiable_bcrypt_hash():
    hashed = hash_password("Secret123!")

    assert hashed != "Secret123!"
    assert hashed.startswith("$2")
    assert verify_password("Secret123!", hashed) is True
    assert verify_password("Wrong123!", hashed) is False


def test_hash_password_uses_a_random_salt():
    first = hash_password("Secret123!")
    second = hash_password("Secret123!")

    assert first != second
    assert verify_password("Secret123!", first)
    assert verify_password("Secret123!", second)


def test_verify_password_rejects_malformed_hash():
    assert verify_password("Secret123!", "not-a-bcrypt-hash") is False
    assert verify_password("", "") is False


def test_access_token_contains_expected_claims():
    token = create_access_token(42, Role.PRODUCTEUR)

    payload = decode_access_token(token)

    assert payload["sub"] == "42"
    assert payload["role"] == "producteur"
    assert {"iat", "exp"} <= payload.keys()


def test_expired_token_is_rejected():
    token = create_access_token(1, Role.CLIENT, expires_delta=timedelta(seconds=-5))

    with pytest.raises(AuthenticationError):
        decode_access_token(token)


def test_token_signed_with_another_secret_is_rejected():
    forged = jwt.encode(
        {
            "sub": "1",
            "role": "client",
            "iat": 1_700_000_000,
            "exp": 4_000_000_000,
        },
        "another-secret-key-with-at-least-32-bytes!!",
        algorithm="HS256",
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(forged)


def test_malformed_token_is_rejected():
    with pytest.raises(AuthenticationError):
        decode_access_token("not.a.jwt")
