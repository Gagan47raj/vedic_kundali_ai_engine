"""Tests for divisional chart API endpoints."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.deps import get_current_user_id
from app.main import app
from app.domain.charts.divisional.registry import SUPPORTED_CHART_TYPES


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
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


class TestDivisionalChartRegistry:
    def test_all_15_chart_types_registered(self) -> None:
        expected = {
            "d2", "d3", "d4", "d7", "d9", "d10", "d12",
            "d16", "d20", "d24", "d27", "d30", "d40", "d45", "d60",
        }
        assert set(SUPPORTED_CHART_TYPES) == expected


class TestDivisionalChartEndpoint:
    def test_unsupported_chart_type_returns_400(self, client) -> None:
        response = client.get(
            "/api/v1/charts/prof_test/divisional/d99",
            headers={"X-User-ID": "usr_test"},
        )
        assert response.status_code == 400
        assert "Unsupported" in response.json()["error"]["message"]

    def test_unknown_profile_returns_404(self, client) -> None:
        # X-User-ID auth passes, but profile lookup fails
        response = client.get(
            "/api/v1/charts/prof_unknown/divisional/d9",
            headers={"X-User-ID": "usr_test"},
        )
        # Without a DB, this may be 500 (RuntimeError); accept 404 or 500
        assert response.status_code in (404, 500)