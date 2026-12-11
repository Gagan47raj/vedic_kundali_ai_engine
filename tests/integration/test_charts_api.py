"""Integration tests for the D1 chart API endpoint.

Uses FastAPI TestClient with a mocked ProfileService to avoid
requiring a live MongoDB. The chart calculation runs for real
against the ephemeris engine.
"""

from datetime import UTC, date, datetime, time


import pytest
from fastapi.testclient import TestClient

from contextlib import contextmanager
from collections.abc import Iterator
from unittest.mock import AsyncMock

import app.main as main_module

from app.api.v1.deps import get_chart_service, get_current_user_id, get_profile_service
from app.main import app
from app.schemas.profile import ProfileResponse
from app.services.chart_service import ChartService
from app.services.profile_service import ProfileService


def _test_profile() -> ProfileResponse:
    return ProfileResponse(
        id="prof_test",
        user_id="usr_test",
        name="Gagan",
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30, 0),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
        utc_birth_datetime=datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC),
        is_primary=True,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


class _FakeProfileService(ProfileService):
    """Profile service that returns a canned profile for known IDs."""

    async def get_profile(self, *, profile_id: str, user_id: str):
        if profile_id == "prof_test" and user_id == "usr_test":
            return _test_profile()
        return None


@contextmanager
def _make_client(user_id: str = "usr_test") -> Iterator[TestClient]:
    async def _override_user_id() -> str:
        return user_id

    profile_service = _FakeProfileService(repo=None)  # type: ignore[arg-type]
    chart_service = ChartService(profile_service)

    async def _override_chart_service() -> ChartService:
        return chart_service

    app.dependency_overrides[get_current_user_id] = _override_user_id
    app.dependency_overrides[get_chart_service] = _override_chart_service

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _setup_test_environment(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "connect_to_mongo",
        AsyncMock(),
    )

    monkeypatch.setattr(
        main_module,
        "ensure_indexes",
        AsyncMock(),
    )

    monkeypatch.setattr(
        main_module,
        "get_database",
        lambda: None,
    )

    monkeypatch.setattr(
        main_module,
        "close_mongo_connection",
        AsyncMock(),
    )



class TestD1ChartEndpoint:
    def test_returns_200_for_owned_profile(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        assert response.status_code == 200

    def test_returns_404_for_unknown_profile(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_unknown/d1")

        assert response.status_code == 404

    def test_returns_404_for_other_user_profile(self) -> None:
        """Tenant isolation: user usr_other cannot see usr_test's profile."""
        with _make_client(user_id="usr_other") as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        assert response.status_code == 404

    def test_response_shape(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        data = response.json()

        assert response.status_code == 200
        assert data["schema_version"] == "1.0"
        assert data["profile_id"] == "prof_test"
        assert data["ascendant"]["sign_name"] == "Cancer"
        assert len(data["planets"]) == 9
        assert len(data["houses"]) == 12
        assert len(data["signs"]) == 12
        assert len(data["conjunctions"]) == 1
        assert len(data["aspects"]) == 19

    def test_conventions_in_response(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        data = response.json()
        assert response.status_code == 200

        conventions = data["conventions_used"]
        assert conventions["ayanamsa"] == "LAHIRI"
        assert conventions["node_type"] == "mean"
        assert conventions["house_system"] == "WHOLE_SIGN"

    def test_mercury_combust_in_response(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        data = response.json()
        assert response.status_code == 200

        mercury = data["planets"]["MERCURY"]
        assert mercury["is_retrograde"] is True
        assert mercury["combustion"]["is_combust"] is True

    def test_house_1_is_cancer(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/charts/prof_test/d1")

        data = response.json()
        assert response.status_code == 200
        assert data["houses"]["1"]["sign_name"] == "Cancer"
        assert data["houses"]["1"]["house_lord"] == "Moon"
