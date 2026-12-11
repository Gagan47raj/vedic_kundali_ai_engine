"""Integration test: verify index creation is idempotent and correctly configured.

Requires a running MongoDB at MONGODB_URI. Skips otherwise.
"""

import os

import pytest
from pymongo import AsyncMongoClient

from app.core.indexes import ensure_indexes


@pytest.mark.asyncio
async def test_ensure_indexes_creates_expected_indexes() -> None:
    uri = os.getenv("MONGODB_URI")
    if not uri:
        pytest.skip("MONGODB_URI not set; skipping index integration test.")

    client = AsyncMongoClient(uri)
    try:
        # Use a dedicated test database to avoid polluting the app database
        test_db = client["vedic_kundali_test_indexes"]
        await test_db.users.drop()
        await test_db.profiles.drop()

        # First run creates indexes
        await ensure_indexes(test_db)

        user_indexes = await test_db.users.index_information()
        profile_indexes = await test_db.profiles.index_information()

        assert "uq_users_user_id" in user_indexes
        assert "uq_users_email" in user_indexes
        assert "uq_profiles_profile_id" in profile_indexes
        assert "idx_profiles_user_created" in profile_indexes
        assert "uq_profiles_one_primary_per_user" in profile_indexes

        # Verify partial filter on the primary index
        primary_spec = profile_indexes["uq_profiles_one_primary_per_user"]
        assert primary_spec.get("partialFilterExpression") == {"is_primary": True}
        assert primary_spec.get("unique") is True

        # Second run must not raise (idempotent)
        await ensure_indexes(test_db)

    finally:
        await client.close()