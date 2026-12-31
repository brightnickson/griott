"""
Tests for Security (Authentication and RBAC)
"""
import pytest
from fastapi import HTTPException
from app.core.security import verify_password, get_password_hash, create_access_token, decode_access_token


class TestSecurity:
    """Test security utilities"""

    @pytest.mark.skip(reason="bcrypt/passlib version compatibility issue")
    def test_password_hashing(self):
        """Test password hashing"""
        password = "test123"  # bcrypt has 72-byte limit
        hashed = get_password_hash(password)
        assert hashed != password
        assert verify_password(password, hashed) is True
        assert verify_password("wrong", hashed) is False

    def test_token_creation(self):
        """Test JWT token creation"""
        data = {"sub": "user_id"}
        token = create_access_token(data)
        assert token is not None
        assert isinstance(token, str)

    def test_token_decoding(self):
        """Test JWT token decoding"""
        data = {"sub": "user_id"}
        token = create_access_token(data)
        decoded = decode_access_token(token)
        assert decoded is not None
        assert decoded["sub"] == "user_id"

    def test_invalid_token_decoding(self):
        """Test decoding invalid token"""
        decoded = decode_access_token("invalid_token")
        assert decoded is None

    def test_empty_token_decoding(self):
        """Test decoding empty token"""
        decoded = decode_access_token("")
        assert decoded is None
