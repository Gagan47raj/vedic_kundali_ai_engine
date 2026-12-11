"""Integration tests for registration and login endpoints."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.auth import get_auth_service
from app.main import app


@pytest.fixture(autouse=True)
def _test_app_lifecycle(monkeypatch):
    async def _noop(*args, **kwargs):
        return None

    async def _mock_check_db():
        return True

    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)  # <-- ADD THIS
    monkeypatch.setattr(
        "app.api.v1.health.check_database_health", _mock_check_db
    )

    class _FakeAuthService:
        async def register(self, request):
            from app.schemas.auth import UserResponse
            return UserResponse(
                user_id="usr_test", email=request.email
            )
        async def login(self, request):
            from fastapi import HTTPException, status
            # Simulate credential validation: only "correct_password" is valid.
            if request.password != "correct_password":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password.",
                )
            from app.schemas.auth import TokenResponse
            return TokenResponse(access_token="fake-token", user_id="usr_test")

    app.dependency_overrides[get_auth_service] = lambda: _FakeAuthService()


    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


class TestRegister:
    def test_register_validation_short_password(self, client) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "new@example.com", "password": "short"},
        )
        assert response.status_code == 422

    def test_register_invalid_email(self, client) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "validpassword123"},
        )
        assert response.status_code == 422


class TestLogin:
    def test_login_validation(self, client) -> None:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "pass"},
        )
        assert response.status_code in (401, 422)


class TestProtectedWithJWT:
    def test_expired_or_invalid_token(self, client) -> None:
        response = client.get(
            "/api/v1/profiles",
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert response.status_code == 401

    def test_malformed_bearer(self, client) -> None:
        response = client.get(
            "/api/v1/profiles",
            headers={"Authorization": "NotBearer token"},
        )
        assert response.status_code == 401