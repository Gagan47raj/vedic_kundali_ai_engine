"""Integration tests for the Dasha API endpoint."""

from datetime import UTC, date, datetime, time

import pytest
from fastapi.testclient import TestClient

from contextlib import contextmanager
from collections.abc import Iterator

from app import main as main_module

from app.api.v1.deps import (
    get_current_user_id,
    get_dasha_service,
)
from app.main import app
from app.schemas.profile import ProfileResponse
from app.services.dasha_service import DashaService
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
    async def get_profile(self, *, profile_id: str, user_id: str):
        if profile_id == "prof_test" and user_id == "usr_test":
            return _test_profile()
        return None

@pytest.fixture(autouse=True)
def _test_app_lifecycle(monkeypatch):
    async def _noop(*args, **kwargs):
        return None

    # Keep the real application lifespan, but avoid a real MongoDB connection.
    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda:None)

    yield

    app.dependency_overrides.clear()
    
@contextmanager
def _make_client(user_id: str = "usr_test") -> Iterator[TestClient]:
    async def _override_user_id() -> str:
        return user_id

    profile_service = _FakeProfileService(repo=None)  # type: ignore[arg-type]
    dasha_service = DashaService(profile_service)

    async def _override_dasha_service() -> DashaService:
        return dasha_service

    app.dependency_overrides[get_current_user_id] = _override_user_id
    app.dependency_overrides[get_dasha_service] = _override_dasha_service

    # Entering this context executes FastAPI's lifespan.
    with TestClient(app) as client:
        yield client


@pytest.fixture(autouse=True)
def _clear_overrides():
    yield
    app.dependency_overrides.clear()



class TestDashaEndpoint:
    def test_returns_200_for_owned_profile(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/dasha/prof_test/tree")

        assert response.status_code == 200

    def test_returns_404_for_unknown_profile(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/dasha/prof_unknown/tree")

        assert response.status_code == 404

    def test_returns_404_for_other_user(self) -> None:
        with _make_client(user_id="usr_other") as client:
            response = client.get("/api/v1/dasha/prof_test/tree")

        assert response.status_code == 404

    def test_response_shape(self) -> None:
        with _make_client() as client:
            data = client.get("/api/v1/dasha/prof_test/tree").json()

        assert data["schema_version"] == "1.0"
        assert data["profile_id"] == "prof_test"
        assert len(data["mahadashas"]) == 10

    def test_moon_longitude_recorded(self) -> None:
        with _make_client() as client:
            data = client.get("/api/v1/dasha/prof_test/tree").json()

        assert 304.0 < data["moon_longitude"] < 305.0

    def test_first_mahadasha_is_mars(self) -> None:
        with _make_client() as client:
            data = client.get("/api/v1/dasha/prof_test/tree").json()

        assert data["mahadashas"][0]["lord"] == "MARS"
        assert data["mahadashas"][0]["is_balance"] is True

    def test_each_mahadasha_has_antardashas(self) -> None:
        with _make_client() as client:
            data = client.get("/api/v1/dasha/prof_test/tree").json()

        for md in data["mahadashas"]:
            assert len(md["antardashas"]) == 9

    def test_each_antardasha_has_pratyantardashas(self) -> None:
        with _make_client() as client:
            data = client.get("/api/v1/dasha/prof_test/tree").json()

        for md in data["mahadashas"]:
            for ad in md["antardashas"]:
                assert len(ad["pratyantardashas"]) == 9

    def test_cycles_parameter(self) -> None:
        with _make_client() as client:
            data = client.get(
                "/api/v1/dasha/prof_test/tree?cycles=2"
            ).json()

        assert len(data["mahadashas"]) == 19

class TestActiveDashaEndpoint:
    def test_active_at_birth(self) -> None:
        with _make_client() as client:
            response = client.get(
                "/api/v1/dasha/prof_test/active?at=1999-11-16T18:00:00Z"
            )
        assert response.status_code == 200
        data = response.json()
        assert data["mahadasha"]["lord"] == "MARS"
        assert data["mahadasha"]["is_balance"] is True

    def test_active_2025(self) -> None:
        with _make_client() as client:
            response = client.get(
                "/api/v1/dasha/prof_test/active?at=2025-06-15T12:00:00Z"
            )
        assert response.status_code == 200
        data = response.json()
        assert data["mahadasha"]["lord"] == "JUPITER"

    def test_active_returns_404_outside_range(self) -> None:
        with _make_client() as client:
            response = client.get(
                "/api/v1/dasha/prof_test/active?at=1900-01-01T00:00:00Z"
            )
        assert response.status_code == 404

    def test_active_requires_datetime_param(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/dasha/prof_test/active")
        assert response.status_code == 422


class TestTimelineEndpoint:
    def test_timeline_200(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/dasha/prof_test/timeline")
        assert response.status_code == 200

    def test_timeline_default_mahadasha_only(self) -> None:
        with _make_client() as client:
            data = client.get(
                "/api/v1/dasha/prof_test/timeline?level=mahadasha"
            ).json()
        assert data["total"] == 10
        assert len(data["periods"]) == 10

    def test_timeline_filter_antardasha(self) -> None:
        with _make_client() as client:
            data = client.get(
                "/api/v1/dasha/prof_test/timeline?level=antardasha"
            ).json()
        assert data["total"] == 90
        assert len(data["periods"]) <= 50  # default limit

    def test_timeline_pagination(self) -> None:
        with _make_client() as client:
            data = client.get(
                "/api/v1/dasha/prof_test/timeline?level=mahadasha&limit=3&skip=2"
            ).json()
        assert len(data["periods"]) == 3
        assert data["skip"] == 2
        assert data["limit"] == 3
        assert data["total"] == 10

    def test_timeline_pratyantardasha_filter(self) -> None:
        with _make_client() as client:
            data = client.get(
                "/api/v1/dasha/prof_test/timeline?level=pratyantardasha"
            ).json()
        assert data["total"] == 810
        assert len(data["periods"]) <= 50

    def test_timeline_404_for_unknown_profile(self) -> None:
        with _make_client() as client:
            response = client.get("/api/v1/dasha/prof_unknown/timeline")
        assert response.status_code == 404

    def test_timeline_404_for_other_user(self) -> None:
        with _make_client(user_id="usr_other") as client:
            response = client.get("/api/v1/dasha/prof_test/timeline")
        assert response.status_code == 404