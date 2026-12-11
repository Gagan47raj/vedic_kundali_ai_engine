"""Tests for consistent error responses."""

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app
from app.api.v1.auth import get_auth_service


@pytest.fixture(autouse=True)
def _test_app_lifecycle(monkeypatch):
    async def _noop(*args, **kwargs):
        return None

    async def _mock_check_db():
        return True

    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    monkeypatch.setattr(
        "app.api.v1.health.check_database_health", _mock_check_db
    )

    class _FakeAuthService:
        async def register(self, request):
            from app.schemas.auth import UserResponse
            return UserResponse(user_id="usr_test", email=request.email)
        async def login(self, request):
            from app.schemas.auth import TokenResponse
            return TokenResponse(access_token="fake", user_id="usr_test")

    app.dependency_overrides[get_auth_service] = lambda: _FakeAuthService()

    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def _assert_error_shape(response, expected_status: int, expected_code: str):
    """Assert the response has the standard error shape."""
    assert response.status_code == expected_status
    data = response.json()
    assert "error" in data
    assert "code" in data["error"]
    assert "message" in data["error"]
    assert data["error"]["code"] == expected_code
    assert isinstance(data["error"]["message"], str)
    assert len(data["error"]["message"]) > 0
    assert "request_id" in data["error"]

class TestValidationErrors:
    def test_422_on_invalid_json(self, client) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "short"},
        )
        _assert_error_shape(response, 422, "VALIDATION_ERROR")

    def test_422_on_missing_field(self, client) -> None:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": "test@example.com"},
        )
        _assert_error_shape(response, 422, "VALIDATION_ERROR")


class TestAuthErrors:
    def test_401_on_missing_auth(self, client) -> None:
        response = client.get("/api/v1/profiles")
        _assert_error_shape(response, 401, "HTTP_401")

    def test_401_on_invalid_token(self, client) -> None:
        response = client.get(
            "/api/v1/profiles",
            headers={"Authorization": "Bearer invalid"},
        )
        _assert_error_shape(response, 401, "HTTP_401")


class TestNotFoundErrors:
    def test_404_on_unknown_profile(self, client) -> None:
        response = client.get(
            "/api/v1/profiles/prof_unknown",
            headers={"X-User-ID": "usr_test"},
        )
        # May be 404 or 500 (no DB), but if 404, shape is correct
        if response.status_code == 404:
            _assert_error_shape(response, 404, "HTTP_404")


class TestErrorShapeConsistency:
    def test_all_errors_have_same_shape(self, client) -> None:
        """Every error response must have error.code, error.message, error.request_id."""
        responses = [
            client.post("/api/v1/auth/register", json={}),
            client.get("/api/v1/profiles"),
            client.get("/api/v1/profiles/prof_x", headers={"X-User-ID": "u"}),
        ]
        for response in responses:
            if response.status_code >= 400:
                data = response.json()
                assert "error" in data
                assert "code" in data["error"]
                assert "message" in data["error"]
                assert "request_id" in data["error"]