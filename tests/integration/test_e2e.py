"""End-to-end integration test: full user journey.

Requires a real MongoDB. Skips if MONGODB_URI is not set.

Journey:
1. Register a user
2. Login and get JWT
3. Create a profile
4. Retrieve the profile
5. Fetch the D1 chart
6. Fetch the dasha tree
7. Fetch the transit timeline
8. Compute compatibility (requires two profiles)
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app


pytestmark = pytest.mark.skipif(
    not os.environ.get("MONGODB_URI"),
    reason="MONGODB_URI not set; skipping end-to-end test",
)


@pytest.fixture(scope="module")
def client():
    """TestClient with the real app (real MongoDB)."""
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="module")
def test_email() -> str:
    """Unique email per test run to avoid collisions."""
    return f"e2e_{uuid.uuid4().hex[:8]}@example.com"


@pytest.fixture(scope="module")
def test_password() -> str:
    return "SecurePassword123!"


class TestFullUserJourney:
    def test_01_register(
        self, client, test_email, test_password
    ) -> None:
        """Register a new user."""
        response = client.post(
            "/api/v1/auth/register",
            json={"email": test_email, "password": test_password},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["email"] == test_email
        assert data["user_id"].startswith("usr_")

    def test_02_login(self, client, test_email, test_password) -> None:
        """Login and get JWT."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": test_email, "password": test_password},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        # Store token for subsequent tests
        self.__class__.token = data["access_token"]

    def test_03_create_profile(self, client) -> None:
        """Create a profile using the JWT."""
        token = getattr(self.__class__, "token", None)
        assert token is not None, "Login must run before profile creation"
        response = client.post(
            "/api/v1/profiles",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "E2E Test",
                "date_of_birth": "1999-11-16",
                "time_of_birth": "23:30:00",
                "place_of_birth": "Delhi, India",
                "latitude": 28.62137,
                "longitude": 77.2148,
                "timezone": "Asia/Kolkata",
            },
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["name"] == "E2E Test"
        assert data["timezone"] == "Asia/Kolkata"
        assert data["utc_birth_datetime"].startswith("1999-11-16T18:00:00")
        self.__class__.profile_id = data["id"]

    def test_04_get_profile(self, client) -> None:
        """Retrieve the created profile."""
        token = getattr(self.__class__, "token", None)
        profile_id = getattr(self.__class__, "profile_id", None)
        assert token and profile_id
        response = client.get(
            f"/api/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["id"] == profile_id

    def test_05_get_d1_chart(self, client) -> None:
        """Fetch the D1 chart."""
        token = getattr(self.__class__, "token", None)
        profile_id = getattr(self.__class__, "profile_id", None)
        response = client.get(
            f"/api/v1/charts/{profile_id}/d1",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["schema_version"] == "1.0"
        assert data["ascendant"]["sign_name"] == "Cancer"
        assert len(data["planets"]) == 9
        assert len(data["houses"]) == 12

    def test_06_get_dasha_tree(self, client) -> None:
        """Fetch the dasha tree."""
        token = getattr(self.__class__, "token", None)
        profile_id = getattr(self.__class__, "profile_id", None)
        response = client.get(
            f"/api/v1/dasha/{profile_id}/tree",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["schema_version"] == "1.0"
        assert len(data["mahadashas"]) == 10

    def test_07_get_transit_timeline(self, client) -> None:
        """Fetch the transit timeline for a 7-day window."""
        token = getattr(self.__class__, "token", None)
        profile_id = getattr(self.__class__, "profile_id", None)
        response = client.get(
            f"/api/v1/transits/{profile_id}/timeline",
            headers={"Authorization": f"Bearer {token}"},
            params={"from": "2025-01-01T00:00:00Z", "to": "2025-01-07T00:00:00Z"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["schema_version"] == "1.0"
        assert "events" in data
        assert data["total"] >= 0

    def test_08_compatibility(self, client) -> None:
        """Compute compatibility between two profiles (the same profile twice)."""
        token = getattr(self.__class__, "token", None)
        profile_id = getattr(self.__class__, "profile_id", None)
        response = client.post(
            "/api/v1/compatibility/ashtakoota",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "bride_profile_id": profile_id,
                "groom_profile_id": profile_id,
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 25  # self-match score
        assert data["max_total"] == 36
