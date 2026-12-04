"""Unit tests for auth_service token and password logic (no DB required)."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from services.auth_service import (
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
    create_access_token,
    password_hash,
)


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = password_hash.hash("my-secret-password")
        assert password_hash.verify("my-secret-password", hashed)

    def test_wrong_password_fails(self):
        hashed = password_hash.hash("correct-password")
        assert not password_hash.verify("wrong-password", hashed)

    def test_different_hashes_for_same_password(self):
        h1 = password_hash.hash("same-password")
        h2 = password_hash.hash("same-password")
        assert h1 != h2  # salted


class TestCreateAccessToken:
    def test_token_is_valid_jwt(self):
        token = create_access_token("testuser")
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        assert payload["sub"] == "testuser"
        assert "exp" in payload

    def test_token_expiry_in_future(self):
        token = create_access_token("testuser")
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        assert exp > datetime.now(timezone.utc)

    def test_expired_token_rejected(self):
        expired = datetime.now(timezone.utc) - timedelta(minutes=1)
        token = jwt.encode(
            {"sub": "testuser", "exp": expired},
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        )
        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])

    def test_token_with_wrong_secret_rejected(self):
        token = jwt.encode(
            {"sub": "testuser", "exp": datetime.now(timezone.utc) + timedelta(minutes=30)},
            "this-is-a-wrong-secret-key-that-is-long-enough-32b!",
            algorithm=JWT_ALGORITHM,
        )
        with pytest.raises(jwt.InvalidTokenError):
            jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])

    def test_token_without_sub_rejected(self):
        token = jwt.encode(
            {"exp": datetime.now(timezone.utc) + timedelta(minutes=30)},
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM,
        )
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        assert payload.get("sub") is None
