"""Integration tests for authentication."""

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app
from app.api.v1.deps import get_profile_repository
from app.schemas.profile import ProfileListResponse, ProfileResponse


class _FakeProfileRepo:
    async def list_by_user(self, *, user_id: str, skip: int = 0, limit: int = 50):
        return 0, []
    async def find_by_id(self, *, profile_id: str, user_id: str):
        return None

    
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
        "app.api.v1.health.check_database_health",
        _mock_check_db,
    )
    
    app.dependency_overrides[get_profile_repository] = lambda: _FakeProfileRepo()

    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


class TestPublicEndpoints:
    def test_root_health_no_auth(self, client) -> None:
        """GET /health is public."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_api_v1_health_no_auth(self, client) -> None:
        """GET /api/v1/health is public."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    def test_api_root_no_auth(self, client) -> None:
        """GET /api/v1/ is public."""
        response = client.get("/api/v1/")
        assert response.status_code == 200


class TestProtectedEndpoints:
    def test_profiles_requires_auth(self, client) -> None:
        """GET /api/v1/profiles without auth -> 401."""
        response = client.get("/api/v1/profiles")
        assert response.status_code == 401

    def test_charts_requires_auth(self, client) -> None:
        """GET /api/v1/charts/{profile_id}/d1 without auth -> 401."""
        response = client.get("/api/v1/charts/prof_test/d1")
        assert response.status_code == 401

    def test_dasha_requires_auth(self, client) -> None:
        """GET /api/v1/dasha/{profile_id}/tree without auth -> 401."""
        response = client.get("/api/v1/dasha/prof_test/tree")
        assert response.status_code == 401

    def test_compatibility_requires_auth(self, client) -> None:
        """POST /api/v1/compatibility/ashtakoota without auth -> 401."""
        response = client.post(
            "/api/v1/compatibility/ashtakoota",
            json={},
        )
        assert response.status_code == 401


class TestUserHeaderFallback:
    def test_profiles_with_x_user_id(self, client) -> None:
        """GET /api/v1/profiles with X-User-ID -> not 401."""
        response = client.get(
            "/api/v1/profiles",
            headers={"X-User-ID": "usr_test"},
        )
        # The endpoint may return 500 (no DB) or 200, but not 401
        assert response.status_code != 401

    def test_charts_with_x_user_id(self, client) -> None:
        response = client.get(
            "/api/v1/charts/prof_test/d1",
            headers={"X-User-ID": "usr_test"},
        )
        assert response.status_code != 401