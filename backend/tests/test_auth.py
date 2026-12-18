import jwt
import pytest

from app.auth import create_access_token, hash_password, read_user_id, verify_password
from app.config import get_settings
from app.exceptions import NotAuthenticated


def test_passwords_are_hashed_and_verified():
    hashed = hash_password("correct horse")
    assert hashed != "correct horse"
    assert verify_password("correct horse", hashed)
    assert not verify_password("wrong horse", hashed)


def test_token_round_trip():
    token, expires_in = create_access_token(42)
    assert read_user_id(token) == 42
    assert expires_in > 0


def test_tampered_and_foreign_tokens_are_rejected():
    token, _ = create_access_token(42)
    with pytest.raises(NotAuthenticated):
        read_user_id(token[:-2] + "xx")
    forged = jwt.encode({"sub": "42", "exp": 9999999999}, "x" * 40, algorithm="HS256")
    with pytest.raises(NotAuthenticated):
        read_user_id(forged)


def test_expired_tokens_are_rejected():
    expired = jwt.encode({"sub": "42", "exp": 1}, get_settings().jwt_secret, algorithm="HS256")
    with pytest.raises(NotAuthenticated, match="expired"):
        read_user_id(expired)
