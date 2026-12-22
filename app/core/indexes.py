"""MongoDB collection indexes and startup initialization."""

import logging
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

logger = logging.getLogger(__name__)


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create all required indexes. Idempotent: safe to run on every startup.

    MongoDB's create_index is a no-op if an index with the same spec exists.
    """
    # users: user_id is the application-level identifier
    await db.users.create_index(
        [("user_id", ASCENDING)],
        unique=True,
        name="uq_users_user_id",
    )
    await db.users.create_index(
        [("email", ASCENDING)],
        unique=True,
        name="uq_users_email",
    )

    # profiles: tenant-scoped queries always filter by user_id first
    await db.profiles.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="idx_profiles_user_created",
    )
    await db.profiles.create_index(
        [("profile_id", ASCENDING)],
        unique=True,
        name="uq_profiles_profile_id",
    )

    # Partial unique index: at most one primary profile per user.
    # Only documents with is_primary=true are indexed.
    await db.profiles.create_index(
        [("user_id", ASCENDING), ("is_primary", ASCENDING)],
        unique=True,
        partialFilterExpression={"is_primary": True},
        name="uq_profiles_one_primary_per_user",
    )

    logger.info("MongoDB indexes ensured for collections: users, profiles")

    # kundali_snapshots: exactly one stored kundali per profile
    await db.kundali_snapshots.create_index(
        [("profile_id", ASCENDING)],
        unique=True,
        name="uq_kundali_snapshots_profile_id",
    )
    await db.kundali_snapshots.create_index(
        [("user_id", ASCENDING)],
        name="idx_kundali_snapshots_user",
    )

        # conversations: tenant-scoped queries filter by user_id
    await db.conversations.create_index(
        [("user_id", ASCENDING), ("updated_at", DESCENDING)],
        name="idx_conversations_user_updated",
    )

    await db.conversations.create_index(
        [("conversation_id", ASCENDING)],
        unique=True,
        name="uq_conversations_conversation_id",
    )
    
    logger.info(
        "MongoDB indexes ensured for collections: users, profiles, conversations"
    )

    # interpretation panel: one cached document per profile, and one
    # verification answer per (profile, period)
    await db.interpretations.create_index(
        [("profile_id", ASCENDING)],
        unique=True,
        name="uq_interpretations_profile_id",
    )
    await db.interpretation_verifications.create_index(
        [("profile_id", ASCENDING), ("period_id", ASCENDING)],
        unique=True,
        name="uq_interpretation_verifications_profile_period",
    )

    # career alignment: one cached document per profile
    await db.career_alignments.create_index(
        [("profile_id", ASCENDING)],
        unique=True,
        name="uq_career_alignments_profile_id",
    )

    # daily gochar: one cached card per profile per local date
    await db.daily_gochar.create_index(
        [("profile_id", ASCENDING), ("date", ASCENDING)],
        unique=True,
        name="uq_daily_gochar_profile_date",
    )
