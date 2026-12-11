"""User repository: MongoDB access for the users collection."""

from datetime import datetime, timezone
import secrets

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError


class UserRepository:
    """Tenant-scoped access to the users collection."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection = db.users

    @staticmethod
    def _generate_user_id() -> str:
        return f"usr_{secrets.token_urlsafe(16)}"

    async def create_user(
        self, email: str, password_hash: str
    ) -> dict:
        """Insert a new user and return the stored document.

        Raises DuplicateKeyError if the email already exists.
        """
        now = datetime.now(timezone.utc)
        user_id = self._generate_user_id()
        doc = {
            "user_id": user_id,
            "email": email,
            "password_hash": password_hash,
            "created_at": now,
            "updated_at": now,
        }
        result = await self._collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def find_by_email(self, email: str) -> dict | None:
        return await self._collection.find_one({"email": email})

    async def find_by_user_id(self, user_id: str) -> dict | None:
        return await self._collection.find_one({"user_id": user_id})