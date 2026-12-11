"""MongoDB async connection lifecycle."""

from typing import Any

from app.core.config import Settings
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError


_client: AsyncMongoClient[Any] | None = None
_database: AsyncDatabase[Any] | None = None


async def connect_to_mongo(settings: Settings) -> None:
    """Create the AsyncMongoClient and verify connectivity via ping.

    Raises RuntimeError if the server is unreachable.
    """
    global _client, _database

    _client = AsyncMongoClient(settings.mongodb_uri)
    await _client.admin.command({"ping": 1})
    _database = _client[settings.mongodb_db_name]


async def close_mongo_connection() -> None:
    """Close the AsyncMongoClient. Safe to call if the client was never created."""
    global _client, _database
    if _client is not None:
        await _client.close()
    _client = None
    _database = None


def get_database() -> AsyncDatabase[Any]:
    """Return the application database. Raises if called before connect_to_mongo()."""
    if _database is None:
        raise RuntimeError("MongoDB is not connected. Ensure connect_to_mongo() ran at startup.")
    return _database

def get_client() -> AsyncMongoClient[Any]:
    """Return the AsyncMongoClient. Used by index initialization."""
    if _client is None:
        raise RuntimeError(
            "MongoDB client is not connected. Ensure connect_to_mongo() ran at startup."
        )
    return _client

async def check_database_health() -> bool:
    """Ping MongoDB over the existing client.

    Returns True if the server responds with ok=1, False otherwise.
    Does not raise; intended for use in health endpoints.
    """
    if _client is None:
        return False
    try:
        result = await _client.admin.command({"ping": 1})
        return result.get("ok") == 1.0
    except PyMongoError:
        return False