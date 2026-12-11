"""Integration tests for user and profile repositories.

Requires a running MongoDB at MONGODB_URI. Skips otherwise.
Uses a dedicated test database to avoid polluting application data.
"""

import os
import asyncio
from datetime import date, datetime, time, timezone

import pytest
from pymongo import AsyncMongoClient

from app.repositories.profile_repo import ProfileRepository
from app.repositories.user_repo import UserRepository


@pytest.fixture
async def test_db():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        pytest.skip("MONGODB_URI not set; skipping repository integration tests.")

    client = AsyncMongoClient(uri)
    db = client["vedic_kundali_test_repos"]
    # Clean slate
    await db.users.drop()
    await db.profiles.drop()
    try:
        yield db
    finally:
        await db.users.drop()
        await db.profiles.drop()
        await client.close()


@pytest.mark.asyncio
async def test_user_create_and_find(test_db) -> None:
    repo = UserRepository(test_db)
    doc = await repo.create_user("test@example.com","dummyhash")
    assert doc["user_id"].startswith("usr_")
    assert doc["email"] == "test@example.com"

    found = await repo.find_by_user_id(doc["user_id"])
    assert found is not None
    assert found["email"] == "test@example.com"

    by_email = await repo.find_by_email("test@example.com")
    assert by_email is not None
    assert by_email["user_id"] == doc["user_id"]


@pytest.mark.asyncio
async def test_profile_create_and_tenant_isolation(test_db) -> None:
    user_repo = UserRepository(test_db)
    profile_repo = ProfileRepository(test_db)

    user_a = await user_repo.create_user("a@example.com","dummyhash")
    user_b = await user_repo.create_user("b@example.com","dummyhash")

    profile = await profile_repo.create_profile(
        user_id=user_a["user_id"],
        name="Gagan",
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
        utc_birth_datetime=datetime(1999, 11, 16, 18, 0, tzinfo=timezone.utc),
    )
    assert profile.id.startswith("prof_")
    assert profile.user_id == user_a["user_id"]

    # Owner can read
    found = await profile_repo.find_by_id(
        profile_id=profile.id, user_id=user_a["user_id"]
    )
    assert found is not None
    assert found.name == "Gagan"

    # Other user cannot read (tenant isolation)
    not_found = await profile_repo.find_by_id(
        profile_id=profile.id, user_id=user_b["user_id"]
    )
    assert not_found is None

    # Other user cannot delete
    deleted = await profile_repo.delete_profile(
        profile_id=profile.id, user_id=user_b["user_id"]
    )
    assert deleted is False

    # Owner can delete
    deleted_by_owner = await profile_repo.delete_profile(
        profile_id=profile.id, user_id=user_a["user_id"]
    )
    assert deleted_by_owner is True


@pytest.mark.asyncio
async def test_set_primary_clears_existing(test_db) -> None:
    user_repo = UserRepository(test_db)
    profile_repo = ProfileRepository(test_db)
    user = await user_repo.create_user("primary@example.com","dummyhash")

    def make_profile(name: str):
        return profile_repo.create_profile(
            user_id=user["user_id"],
            name=name,
            date_of_birth=date(1990, 1, 1),
            time_of_birth=time(12, 0),
            place_of_birth="Test",
            latitude=0.0,
            longitude=0.0,
            timezone="UTC",
            utc_birth_datetime=datetime(1990, 1, 1, 12, 0, tzinfo=timezone.utc),
        )

    p1 = await make_profile("First")
    p2 = await make_profile("Second")

    await profile_repo.set_primary(profile_id=p1.id, user_id=user["user_id"])
    await profile_repo.set_primary(profile_id=p2.id, user_id=user["user_id"])

    reloaded_p1 = await profile_repo.find_by_id(
        profile_id=p1.id, user_id=user["user_id"]
    )
    reloaded_p2 = await profile_repo.find_by_id(
        profile_id=p2.id, user_id=user["user_id"]
    )
    assert reloaded_p1 is not None and reloaded_p1.is_primary is False
    assert reloaded_p2 is not None and reloaded_p2.is_primary is True

@pytest.mark.asyncio
async def test_concurrent_set_primary_keeps_single_primary(test_db) -> None:
    """Two concurrent set_primary calls must leave exactly one primary profile.

    The partial unique index prevents both from succeeding; the repository's
    retry logic ensures one wins cleanly rather than raising.
    """
    user_repo = UserRepository(test_db)
    profile_repo = ProfileRepository(test_db)
    user = await user_repo.create_user("race@example.com","dummyhash")

    async def make(name: str):
        return await profile_repo.create_profile(
            user_id=user["user_id"],
            name=name,
            date_of_birth=date(1990, 1, 1),
            time_of_birth=time(12, 0),
            place_of_birth="Test",
            latitude=0.0,
            longitude=0.0,
            timezone="UTC",
            utc_birth_datetime=datetime(1990, 1, 1, 12, 0, tzinfo=timezone.utc),
        )

    p1 = await make("A")
    p2 = await make("B")

    # Fire both concurrently. One must win; neither must raise.
    results = await asyncio.gather(
        profile_repo.set_primary(profile_id=p1.id, user_id=user["user_id"]),
        profile_repo.set_primary(profile_id=p2.id, user_id=user["user_id"]),
        return_exceptions=True,
    )
    for r in results:
        assert not isinstance(r, Exception), f"Unexpected exception: {r}"

    # Exactly one primary must exist.
    primary = await profile_repo.find_primary(user_id=user["user_id"])
    assert primary is not None
    assert primary.id in {p1.id, p2.id}

    # The non-primary profile must have is_primary=False.
    other_id = p2.id if primary.id == p1.id else p1.id
    other = await profile_repo.find_by_id(
        profile_id=other_id, user_id=user["user_id"]
    )
    assert other is not None
    assert other.is_primary is False