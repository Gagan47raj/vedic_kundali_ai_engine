"""Integration tests for POST /api/v1/profiles.

Requires MongoDB at MONGODB_URI. Uses a dedicated test database.
"""

import os
from datetime import date, datetime, time, timezone
from app.core.database import get_database
import pytest
from httpx import ASGITransport, AsyncClient
from pymongo import AsyncMongoClient

from app.main import app



@pytest.fixture
async def test_client():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        pytest.skip(
            "MONGODB_URI not set; skipping profiles API integration tests."
        )

    client = AsyncMongoClient(uri)
    db = client["vedic_kundali_test_api"]

    await db.users.drop()
    await db.profiles.drop()

    # Seed a user for the tests.
    await db.users.insert_one(
        {
            "user_id": "usr_test123",
            "email": "test@example.com",
        }
    )

    # Override the exact dependency object used by FastAPI.
    previous_override = app.dependency_overrides.get(get_database)

    app.dependency_overrides[get_database] = lambda: db

    try:
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as ac:
            yield ac

    finally:
        # Restore the previous dependency override.
        if previous_override is None:
            app.dependency_overrides.pop(get_database, None)
        else:
            app.dependency_overrides[get_database] = previous_override

        await db.users.drop()
        await db.profiles.drop()
        await client.close()



@pytest.mark.asyncio
async def test_create_profile_returns_201_and_correct_utc(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi, India",
        "latitude": 28.62137,
        "longitude": 77.2148,
        "timezone": "Asia/Kolkata",
    }
    response = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Gagan"
    assert body["user_id"] == "usr_test123"
    assert body["id"].startswith("prof_")
    # The expected UTC conversion from Phase 0
    assert body["utc_birth_datetime"] == "1999-11-16T18:00:00Z"
    assert body["is_primary"] is False


@pytest.mark.asyncio
async def test_create_profile_without_user_header_returns_401(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    response = await test_client.post("/api/v1/profiles", json=payload)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "HTTP_401"


@pytest.mark.asyncio
async def test_create_profile_invalid_timezone_returns_422(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Not/AZone",
    }
    response = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

@pytest.mark.asyncio
async def test_get_profile_returns_200(test_client) -> None:
    # Create a profile first
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi, India",
        "latitude": 28.62137,
        "longitude": 77.2148,
        "timezone": "Asia/Kolkata",
    }
    create_resp = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert create_resp.status_code == 201
    profile_id = create_resp.json()["id"]

    get_resp = await test_client.get(
        f"/api/v1/profiles/{profile_id}",
        headers={"X-User-ID": "usr_test123"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == profile_id
    assert get_resp.json()["utc_birth_datetime"] == "1999-11-16T18:00:00Z"


@pytest.mark.asyncio
async def test_get_profile_wrong_user_returns_404(test_client) -> None:
    # Create a profile as user A
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    create_resp = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    profile_id = create_resp.json()["id"]

    # User B cannot see it
    get_resp = await test_client.get(
        f"/api/v1/profiles/{profile_id}",
        headers={"X-User-ID": "usr_other"},
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_list_profiles_returns_only_owned(test_client) -> None:
    payload = {
        "name": "P1",
        "date_of_birth": "1990-01-01",
        "time_of_birth": "12:00:00",
        "place_of_birth": "Test",
        "latitude": 0.0,
        "longitude": 0.0,
        "timezone": "UTC",
    }
    await test_client.post(
        "/api/v1/profiles", json=payload, headers={"X-User-ID": "usr_test123"}
    )
    await test_client.post(
        "/api/v1/profiles",
        json={**payload, "name": "P2"},
        headers={"X-User-ID": "usr_other"},
    )

    list_resp = await test_client.get(
        "/api/v1/profiles", headers={"X-User-ID": "usr_test123"}
    )
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "P1"


@pytest.mark.asyncio
async def test_update_profile_name_only_does_not_touch_utc(test_client) -> None:
    payload = {
        "name": "Old Name",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    create_resp = await test_client.post(
        "/api/v1/profiles", json=payload, headers={"X-User-ID": "usr_test123"}
    )
    profile_id = create_resp.json()["id"]
    original_utc = create_resp.json()["utc_birth_datetime"]

    update_resp = await test_client.patch(
        f"/api/v1/profiles/{profile_id}",
        json={"name": "New Name"},
        headers={"X-User-ID": "usr_test123"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["name"] == "New Name"
    assert update_resp.json()["utc_birth_datetime"] == original_utc


@pytest.mark.asyncio
async def test_update_profile_timezone_recomputes_utc(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    create_resp = await test_client.post(
        "/api/v1/profiles", json=payload, headers={"X-User-ID": "usr_test123"}
    )
    profile_id = create_resp.json()["id"]

    # Change timezone to UTC — same local time now maps to 23:30 UTC
    update_resp = await test_client.patch(
        f"/api/v1/profiles/{profile_id}",
        json={"timezone": "UTC"},
        headers={"X-User-ID": "usr_test123"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["timezone"] == "UTC"
    assert update_resp.json()["utc_birth_datetime"] == "1999-11-16T23:30:00Z"

async def _create_profile(client, name: str = "Gagan", user_id: str = "usr_test123") -> str:
    payload = {
        "name": name,
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.62137,
        "longitude": 77.2148,
        "timezone": "Asia/Kolkata",
    }
    resp = await client.post(
        "/api/v1/profiles", json=payload, headers={"X-User-ID": user_id}
    )
    assert resp.status_code == 201
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_set_primary_and_get_primary(test_client) -> None:
    pid = await _create_profile(test_client)

    set_resp = await test_client.put(
        f"/api/v1/profiles/{pid}/primary",
        headers={"X-User-ID": "usr_test123"},
    )
    assert set_resp.status_code == 200
    assert set_resp.json()["is_primary"] is True

    get_resp = await test_client.get(
        "/api/v1/profiles/primary", headers={"X-User-ID": "usr_test123"}
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == pid


@pytest.mark.asyncio
async def test_set_primary_clears_previous(test_client) -> None:
    p1 = await _create_profile(test_client, name="First")
    p2 = await _create_profile(test_client, name="Second")

    await test_client.put(
        f"/api/v1/profiles/{p1}/primary", headers={"X-User-ID": "usr_test123"}
    )
    await test_client.put(
        f"/api/v1/profiles/{p2}/primary", headers={"X-User-ID": "usr_test123"}
    )

    get_resp = await test_client.get(
        "/api/v1/profiles/primary", headers={"X-User-ID": "usr_test123"}
    )
    assert get_resp.json()["id"] == p2

    p1_resp = await test_client.get(
        f"/api/v1/profiles/{p1}", headers={"X-User-ID": "usr_test123"}
    )
    assert p1_resp.json()["is_primary"] is False


@pytest.mark.asyncio
async def test_get_primary_returns_404_when_none(test_client) -> None:
    resp = await test_client.get(
        "/api/v1/profiles/primary", headers={"X-User-ID": "usr_test123"}
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_profile_returns_204_and_removes(test_client) -> None:
    pid = await _create_profile(test_client)
    del_resp = await test_client.delete(
        f"/api/v1/profiles/{pid}", headers={"X-User-ID": "usr_test123"}
    )
    assert del_resp.status_code == 204
    assert del_resp.content == b""

    get_resp = await test_client.get(
        f"/api/v1/profiles/{pid}", headers={"X-User-ID": "usr_test123"}
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_primary_promotes_newest_remaining(test_client) -> None:
    p1 = await _create_profile(test_client, name="Older")
    p2 = await _create_profile(test_client, name="Newer")

    await test_client.put(
        f"/api/v1/profiles/{p1}/primary", headers={"X-User-ID": "usr_test123"}
    )

    # Delete the primary (p1); p2 should become primary automatically.
    await test_client.delete(
        f"/api/v1/profiles/{p1}", headers={"X-User-ID": "usr_test123"}
    )

    primary = await test_client.get(
        "/api/v1/profiles/primary", headers={"X-User-ID": "usr_test123"}
    )
    assert primary.status_code == 200
    assert primary.json()["id"] == p2
    assert primary.json()["is_primary"] is True


@pytest.mark.asyncio
async def test_delete_wrong_user_returns_404(test_client) -> None:
    pid = await _create_profile(test_client, user_id="usr_test123")
    del_resp = await test_client.delete(
        f"/api/v1/profiles/{pid}", headers={"X-User-ID": "usr_other"}
    )
    assert del_resp.status_code == 404

    # Profile still exists for its owner
    get_resp = await test_client.get(
        f"/api/v1/profiles/{pid}", headers={"X-User-ID": "usr_test123"}
    )
    assert get_resp.status_code == 200

@pytest.mark.asyncio
async def test_patch_empty_payload_returns_422(test_client) -> None:
    pid = await _create_profile(test_client)
    resp = await test_client.patch(
        f"/api/v1/profiles/{pid}",
        json={},
        headers={"X-User-ID": "usr_test123"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "at least one field" in resp.json()["error"]["message"].lower()


@pytest.mark.asyncio
async def test_list_profiles_skip_bound(test_client) -> None:
    resp = await test_client.get(
        "/api/v1/profiles",
        params={"skip": 10001},
        headers={"X-User-ID": "usr_test123"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_create_profile_missing_required_field_returns_422(test_client) -> None:
    payload = {
        "name": "Gagan",
        # date_of_birth missing
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    resp = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "date_of_birth" in body["error"]["message"]


@pytest.mark.asyncio
async def test_create_profile_unknown_field_returns_422(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 28.6,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
        "unexpected": "value",
    }
    resp = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert resp.status_code == 422
    assert "unexpected" in resp.json()["error"]["message"]


@pytest.mark.asyncio
async def test_create_profile_latitude_out_of_range_returns_422(test_client) -> None:
    payload = {
        "name": "Gagan",
        "date_of_birth": "1999-11-16",
        "time_of_birth": "23:30:00",
        "place_of_birth": "Delhi",
        "latitude": 91.0,
        "longitude": 77.2,
        "timezone": "Asia/Kolkata",
    }
    resp = await test_client.post(
        "/api/v1/profiles",
        json=payload,
        headers={"X-User-ID": "usr_test123"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"