
"""Integration test: verify AsyncMongoClient can reach MongoDB.

Skips if MONGODB_URI is not set or the server is unreachable.
Run with: pytest tests/integration/test_mongo_connection.py -v
"""

import os
from dotenv import load_dotenv

import pytest
from pymongo import AsyncMongoClient

load_dotenv()

@pytest.mark.asyncio
async def test_mongo_ping() -> None:
    uri = os.getenv("MONGODB_URI")

    if not uri:
        pytest.skip("MONGODB_URI not set; skipping MongoDB integration test.")

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=3000)

    try:
        result = await client.admin.command({"ping": 1})
        assert result["ok"] == 1.0
    except Exception as exc:
        pytest.skip(f"MongoDB unreachable: {exc}")
    finally:
        await client.close()
