"""Integration tests for API root and health endpoints."""

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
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
    monkeypatch.setattr(main_module, "get_database", lambda: None)

    # Mock the database health check to return True
    monkeypatch.setattr(
        "app.api.v1.health.check_database_health",
        _mock_check_db,
    )

    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


class TestApiRoot:
    def test_root_endpoint_returns_200(self, client) -> None:
        response = client.get("/api/v1/")
        assert response.status_code == 200

    def test_root_lists_endpoints(self, client) -> None:
        data = client.get("/api/v1/").json()
        assert data["name"] == "Vedic Kundali API"
        assert data["version"] == "v1"
        assert len(data["endpoints"]) > 0

    def test_root_includes_health(self, client) -> None:
        data = client.get("/api/v1/").json()
        paths = [e["path"] for e in data["endpoints"]]
        assert any("/health" in p for p in paths)

    def test_root_includes_profiles(self, client) -> None:
        data = client.get("/api/v1/").json()
        paths = [e["path"] for e in data["endpoints"]]
        assert any("/profiles" in p for p in paths)

    def test_root_includes_charts(self, client) -> None:
        data = client.get("/api/v1/").json()
        paths = [e["path"] for e in data["endpoints"]]
        assert any("/charts" in p for p in paths)


class TestHealthEndpoint:
    def test_health_returns_200_when_ok(self, client) -> None:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["database"] == "ok"
        assert data["ephemeris"] == "ok"

    def test_health_reports_cache_stats(self, client) -> None:
        data = client.get("/api/v1/health").json()
        assert "cache_stats" in data
        assert "hits" in data["cache_stats"]
        assert "misses" in data["cache_stats"]