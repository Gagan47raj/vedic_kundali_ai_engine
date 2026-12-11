from contextlib import contextmanager
from collections.abc import Iterator
from unittest.mock import patch
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app


@contextmanager
def _client_with_mongo_mock(
    db_healthy: bool,
) -> Iterator[TestClient]:
    """Build a TestClient with MongoDB lifecycle and health checks mocked."""

    with patch("app.main.connect_to_mongo", return_value=None):
        with patch("app.main.close_mongo_connection", return_value=None):
            # Prevent the real database initialization during app startup.
            with patch("app.main.get_database", return_value=object()):
                with patch(
                    "app.main.ensure_indexes",
                    new_callable=AsyncMock,
                ):
                    with patch(
                        "app.api.v1.health.check_database_health",
                        return_value=db_healthy,
                    ):
                        with TestClient(app) as client:
                            yield client


def test_root_health() -> None:
    with _client_with_mongo_mock(db_healthy=True) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_v1_health_database_ok() -> None:
    with _client_with_mongo_mock(db_healthy=True) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["ephemeris"] == "ok"
    assert data["cache"] == "ok"
    assert "cache_stats" in data


def test_api_v1_health_database_unreachable() -> None:
    with _client_with_mongo_mock(db_healthy=False) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "degraded"
    assert data["database"] == "unreachable"
    assert data["ephemeris"] == "ok"
    assert data["cache"] == "ok"