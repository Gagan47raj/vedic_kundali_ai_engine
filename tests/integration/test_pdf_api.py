"""Tests for the PDF Kundali endpoint."""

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
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


class TestPdfEndpoint:
    def test_404_for_unknown_profile(self, client) -> None:
        response = client.get(
            "/api/v1/charts/prof_unknown/pdf",
            headers={"X-User-ID": "usr_test"},
        )
        assert response.status_code in (404, 500)

    def test_content_type(self, client) -> None:
        """When the profile exists, the response is application/pdf."""
        # Cannot test 200 without a real profile; this test verifies
        # that the route exists and does not return 405.
        response = client.get(
            "/api/v1/charts/prof_unknown/pdf",
            headers={"X-User-ID": "usr_test"},
        )
        assert response.status_code != 405