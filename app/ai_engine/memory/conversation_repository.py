"""MongoDB-backed conversation repository.

Mirrors app.repositories.profile_repo.ProfileRepository in structure:
- The collection is opened with tz_aware=True so datetimes are aware.
- Every read/write filters by user_id. There is no cross-tenant path.
- Methods return None when the conversation is not found or not owned.
- Idempotent create is not supported; callers generate conversation_id
  once and pass it in.

Sliding window: append_message() trims the messages array to the last
`max_messages` entries before writing, so a long conversation cannot grow
unbounded in Mongo or in the LLM prompt.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone as dt_timezone

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase

from app.ai_engine.memory.conversation_models import (
    ConversationDocument,
    ConversationSummary,
    MessageDocument,
)


_AWARE_OPTS = CodecOptions(tz_aware=True)
DEFAULT_MAX_MESSAGES = 40  # 20 turns


class ConversationRepository:
    """Tenant-scoped access to the conversations collection."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection = db.conversations.with_options(
            codec_options=_AWARE_OPTS
        )

    @staticmethod
    def generate_conversation_id() -> str:
        return f"conv_{secrets.token_urlsafe(16)}"

    @staticmethod
    def generate_message_id() -> str:
        return f"msg_{secrets.token_urlsafe(16)}"

    @staticmethod
    def _doc_to_model(doc: dict) -> ConversationDocument:
        return ConversationDocument(
            conversation_id=doc["conversation_id"],
            user_id=doc["user_id"],
            profile_id=doc["profile_id"],
            title=doc.get("title", "New conversation"),
            messages=[
                MessageDocument(
                    message_id=m["message_id"],
                    role=m["role"],
                    content=m["content"],
                    language=m.get("language", "en"),
                    created_at=m["created_at"],
                    intent=m.get("intent"),
                    data_used=m.get("data_used", []),
                    sources=m.get("sources", []),
                )
                for m in doc.get("messages", [])
            ],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

    async def create(
        self,
        *,
        user_id: str,
        profile_id: str,
        title: str | None = None,
    ) -> ConversationDocument:
        """Create a new empty conversation and return it."""
        now = datetime.now(dt_timezone.utc)
        conv_id = self.generate_conversation_id()
        doc = {
            "conversation_id": conv_id,
            "user_id": user_id,
            "profile_id": profile_id,
            "title": title or "New conversation",
            "messages": [],
            "created_at": now,
            "updated_at": now,
        }
        await self._collection.insert_one(doc)
        return self._doc_to_model(doc)

    async def find_by_id(
        self, *, conversation_id: str, user_id: str
    ) -> ConversationDocument | None:
        """Return the conversation only if it belongs to user_id."""
        doc = await self._collection.find_one(
            {"conversation_id": conversation_id, "user_id": user_id}
        )
        if doc is None:
            return None
        return self._doc_to_model(doc)

    async def append_message(
        self,
        *,
        conversation_id: str,
        user_id: str,
        message: MessageDocument,
        max_messages: int = DEFAULT_MAX_MESSAGES,
    ) -> ConversationDocument | None:
        """Append a message, trimming old ones if the window is exceeded.

        Returns the updated conversation, or None if not found or not owned.
        The trim is atomic with the write ($push + $slice).
        """
        now = datetime.now(dt_timezone.utc)
        message_doc = {
            "message_id": message.message_id,
            "role": message.role,
            "content": message.content,
            "language": message.language,
            "created_at": message.created_at,
            "intent": message.intent,
            "data_used": list(message.data_used),
            "sources": list(message.sources),
        }

        result = await self._collection.find_one_and_update(
            {"conversation_id": conversation_id, "user_id": user_id},
            {
                "$push": {
                    "messages": {
                        "$each": [message_doc],
                        "$slice": -max_messages,
                    }
                },
                "$set": {"updated_at": now},
            },
            return_document=True,
        )
        if result is None:
            return None
        return self._doc_to_model(result)

    async def update_title(
        self,
        *,
        conversation_id: str,
        user_id: str,
        title: str,
    ) -> bool:
        """Set the conversation title. Returns True if a document was updated."""
        result = await self._collection.update_one(
            {"conversation_id": conversation_id, "user_id": user_id},
            {
                "$set": {
                    "title": title[:120],
                    "updated_at": datetime.now(dt_timezone.utc),
                }
            },
        )
        return result.modified_count == 1

    async def list_for_user(
        self, *, user_id: str, skip: int = 0, limit: int = 20
    ) -> tuple[int, list[ConversationSummary]]:
        """Return (total, page) of the user's conversations, newest first."""
        total = await self._collection.count_documents({"user_id": user_id})
        cursor = (
            self._collection.find(
                {"user_id": user_id},
                {
                    "conversation_id": 1,
                    "profile_id": 1,
                    "title": 1,
                    "created_at": 1,
                    "updated_at": 1,
                    "messages": 1,  # count only; not returned
                },
            )
            .sort("updated_at", -1)
            .skip(skip)
            .limit(limit)
        )
        items: list[ConversationSummary] = []
        async for doc in cursor:
            items.append(
                ConversationSummary(
                    conversation_id=doc["conversation_id"],
                    profile_id=doc["profile_id"],
                    title=doc.get("title", "New conversation"),
                    message_count=len(doc.get("messages", [])),
                    created_at=doc["created_at"],
                    updated_at=doc["updated_at"],
                )
            )
        return total, items

    async def delete(
        self, *, conversation_id: str, user_id: str
    ) -> bool:
        """Delete a conversation scoped to user_id."""
        result = await self._collection.delete_one(
            {"conversation_id": conversation_id, "user_id": user_id}
        )
        return result.deleted_count == 1