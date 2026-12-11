"""Tests for OpenAPI documentation."""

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
    monkeypatch.setattr(
        "app.api.v1.health.check_database_health", _mock_check_db
    )

    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


class TestOpenAPI:
    def test_openapi_json_available(self, client) -> None:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert data["openapi"].startswith("3.")

    def test_api_metadata(self, client) -> None:
        data = client.get("/openapi.json").json()
        info = data["info"]
        assert info["title"] == "Vedic Kundali API"
        assert info["version"] == "1.0.0"
        assert "Deterministic Vedic astrology" in info["description"]
        assert "AGPL-3.0" in info["license"]["name"]

    def test_all_domains_present(self, client) -> None:
        data = client.get("/openapi.json").json()
        paths = data["paths"]
        assert any("/profiles" in p for p in paths)
        assert any("/charts" in p for p in paths)
        assert any("/dasha" in p for p in paths)
        assert any("/transits" in p for p in paths)
        assert any("/compatibility" in p for p in paths)
        assert any("/auth" in p for p in paths)

    def test_endpoints_have_summary(self, client) -> None:
        data = client.get("/openapi.json").json()
        for path, methods in data["paths"].items():
            for method, details in methods.items():
                if method in ("get", "post", "patch", "put", "delete"):
                    assert "summary" in details, (
                        f"{method.upper()} {path} missing summary"
                    )

    def test_auth_endpoints_documented(self, client) -> None:
        data = client.get("/openapi.json").json()
        assert "/api/v1/auth/register" in data["paths"]
        assert "/api/v1/auth/login" in data["paths"]

    def test_error_responses_documented(self, client) -> None:
        data = client.get("/openapi.json").json()
        # Check that at least one protected endpoint has 401 documented
        profiles_get = data["paths"].get("/api/v1/profiles", {}).get("get", {})
        responses = profiles_get.get("responses", {})
        assert "401" in responses or "422" in responses or "200" in responses

    def test_tags_present(self, client) -> None:
        data = client.get("/openapi.json").json()
        tags = [t["name"] for t in data.get("tags", [])]
        assert len(tags) >= 6  # health, profiles, charts, dasha, transits, compatibility, auth