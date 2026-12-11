"""Tests for JWT and password hashing."""

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_and_verify(self) -> None:
        password = "secure_password_123"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed)

    def test_wrong_password_fails(self) -> None:
        hashed = hash_password("correct_password")
        assert not verify_password("wrong_password", hashed)

    def test_different_hashes_for_same_password(self) -> None:
        """Argon2 uses random salts, so hashes differ."""
        h1 = hash_password("password")
        h2 = hash_password("password")
        assert h1 != h2


class TestJWT:
    def test_create_and_decode(self) -> None:
        token = create_access_token("usr_test", "test@example.com")
        payload = decode_access_token(token)
        assert payload["sub"] == "usr_test"
        assert payload["email"] == "test@example.com"

    def test_expired_token(self) -> None:
        """Expired tokens raise InvalidTokenError."""
        import jwt as pyjwt
        from datetime import UTC, datetime, timedelta
        from app.core.config import get_settings

        settings = get_settings()
        payload = {
            "sub": "usr_test",
            "exp": datetime.now(UTC) - timedelta(hours=1),
        }
        token = pyjwt.encode(
            payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
        )
        try:
            decode_access_token(token)
            assert False, "Should have raised InvalidTokenError"
        except pyjwt.ExpiredSignatureError:
            pass