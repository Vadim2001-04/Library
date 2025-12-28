import pytest
from jose import jwt, JWTError
from datetime import datetime, timedelta

from app.auth import (
    create_access_token,
    verify_password,
    get_password_hash,
    SECRET_KEY,
    ALGORITHM
)


def test_password_hashing():
    plain_password = "testpassword123"
    hashed_password = get_password_hash(plain_password)

    assert verify_password(plain_password, hashed_password) is True

    assert verify_password("wrongpassword", hashed_password) is False

    another_password = "anotherpassword"
    another_hash = get_password_hash(another_password)
    assert hashed_password != another_hash


def test_token_creation():
    data = {"sub": "testuser"}
    token = create_access_token(data)

    assert isinstance(token, str)
    assert len(token) > 0

    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded["sub"] == "testuser"
    assert "exp" in decoded


def test_token_expiration():
    data = {"sub": "testuser"}

    expires_delta = timedelta(seconds=1)
    token = create_access_token(data, expires_delta=expires_delta)

    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded["sub"] == "testuser"


def test_token_without_expiration():
    data = {"sub": "testuser"}
    token = create_access_token(data, expires_delta=None)

    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded["sub"] == "testuser"
    assert "exp" in decoded


def test_invalid_token():
    invalid_tokens = [
        "",
        "invalid.token.here",
        "Bearer invalid",
        jwt.encode({"sub": "testuser"}, "wrong_secret", algorithm=ALGORITHM)  # Wrong secret
    ]

    for token in invalid_tokens:
        try:
            jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            assert False, f"Should have raised JWTError for token: {token}"
        except (JWTError, ValueError):
            pass


def test_token_with_extra_data():
    data = {
        "sub": "testuser",
        "extra_field": "extra_value",
        "is_admin": True
    }

    token = create_access_token(data)
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    assert decoded["sub"] == "testuser"
    assert decoded["extra_field"] == "extra_value"
    assert decoded["is_admin"] is True


def test_password_hash_consistency():
    password = "mypassword"

    hash1 = get_password_hash(password)
    hash2 = get_password_hash(password)

    assert hash1 != hash2

    assert verify_password(password, hash1) is True
    assert verify_password(password, hash2) is True


def test_weak_password_handling():
    weak_passwords = [
        "short",
        "",
        "12345678",
        "aaaaaaaa",
    ]

    for password in weak_passwords:
        hash_result = get_password_hash(password)
        assert isinstance(hash_result, str)
        assert len(hash_result) > 0


def test_token_encoding_decoding_symmetry():
    original_data = {
        "sub": "testuser",
        "user_id": 123,
        "email": "test@example.com"
    }

    token = create_access_token(original_data)

    decoded_data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    for key in original_data:
        assert decoded_data[key] == original_data[key]

    assert "exp" in decoded_data
    exp_timestamp = decoded_data["exp"]
    exp_datetime = datetime.fromtimestamp(exp_timestamp)
    assert exp_datetime > datetime.utcnow