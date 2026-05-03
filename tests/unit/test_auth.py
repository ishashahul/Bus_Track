"""
Unit tests for authentication — JWT tokens and password hashing.
"""
import os
import sys
import pytest
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Set test env vars before importing
os.environ["JWT_SECRET_KEY"] = "test_secret_key_for_unit_tests_only"
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["JWT_ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
os.environ["JWT_REFRESH_TOKEN_EXPIRE_DAYS"] = "7"


class TestPasswordHashing:
    """Test password hash and verify functions."""

    def test_hash_password(self):
        from backend.gateway.core.security import hash_password
        hashed = hash_password("test123")
        assert hashed != "test123"
        assert hashed.startswith("$2b$")  # bcrypt prefix

    def test_verify_correct_password(self):
        from backend.gateway.core.security import hash_password, verify_password
        hashed = hash_password("secure_pass")
        assert verify_password("secure_pass", hashed) is True

    def test_verify_wrong_password(self):
        from backend.gateway.core.security import hash_password, verify_password
        hashed = hash_password("correct_pass")
        assert verify_password("wrong_pass", hashed) is False


class TestJWTTokens:
    """Test JWT creation and verification."""

    def test_create_access_token(self):
        from backend.gateway.core.security import create_access_token, decode_token
        token = create_access_token({"sub": "1", "email": "test@test.com", "role": "driver"})
        assert token is not None
        assert len(token.split(".")) == 3  # JWT has 3 parts

    def test_decode_valid_token(self):
        from backend.gateway.core.security import create_access_token, decode_token
        data = {"sub": "42", "email": "driver@test.com", "role": "driver"}
        token = create_access_token(data)
        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == "42"
        assert payload["email"] == "driver@test.com"
        assert payload["role"] == "driver"
        assert payload["type"] == "access"

    def test_decode_invalid_token(self):
        from backend.gateway.core.security import decode_token
        result = decode_token("invalid.token.string")
        assert result is None

    def test_create_refresh_token(self):
        from backend.gateway.core.security import create_refresh_token, decode_token
        data = {"sub": "1", "email": "test@test.com", "role": "admin"}
        token = create_refresh_token(data)
        payload = decode_token(token)

        assert payload is not None
        assert payload["type"] == "refresh"

    def test_token_contains_expiry(self):
        from backend.gateway.core.security import create_access_token, decode_token
        token = create_access_token({"sub": "1", "email": "t@t.com", "role": "passenger"})
        payload = decode_token(token)
        assert "exp" in payload
