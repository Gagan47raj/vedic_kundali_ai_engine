"""Higher-level conversation memory helpers.

Wraps ConversationRepository with the logic the orchestrator needs:
- Build the "conversation history" block for the prompt (last N turns).
- Persist a turn after the orchestrator produces an answer.
- Auto-title a conversation on its first assistant message.

This module does not own auth. The repository filters by user_id; the
orchestrator passes the authenticated user_id from the FastAPI layer.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.ai_engine.memory.conversation_models import (
    ConversationDocument,
    MessageDocument,
)
from app.ai_engine.memory.conversation_repository import ConversationRepository


# Number of prior turns (user + assistant pairs) to include in the prompt.
# The repository stores up to 40 messages (20 turns); the prompt only
# uses the last MAX_HISTORY_TURNS pairs to keep the prompt compact.
MAX_HISTORY_TURNS = 8


class ConversationMemory:
    """Read and write conversation history for prompt construction."""

    def __init__(self, repository: ConversationRepository) -> None:
        self._repo = repository

    async def load(
        self, *, conversation_id: str, user_id: str
    ) -> ConversationDocument | None:
        """Return the conversation if it exists and is owned; else None."""
        return await self._repo.find_by_id(
            conversation_id=conversation_id, user_id=user_id
        )

    async def create(
        self, *, user_id: str, profile_id: str
    ) -> ConversationDocument:
        return await self._repo.create(
            user_id=user_id, profile_id=profile_id
        )

    async def append_user_message(
        self,
        *,
        conversation_id: str,
        user_id: str,
        content: str,
        language: str,
        intent: str | None,
        data_used: list[str] | None = None,
    ) -> ConversationDocument | None:
        msg = MessageDocument(
            message_id=self._repo.generate_message_id(),
            role="user",
            content=content,
            language=language,
            created_at=datetime.now(timezone.utc),
            intent=intent,
            data_used=list(data_used or []),
        )
        return await self._repo.append_message(
            conversation_id=conversation_id, user_id=user_id, message=msg
        )

    async def append_assistant_message(
        self,
        *,
        conversation_id: str,
        user_id: str,
        content: str,
        language: str,
        intent: str | None,
        data_used: list[str] | None = None,
        sources: list[dict] | None = None,
        message_id: str | None = None,
    ) -> ConversationDocument | None:
        msg = MessageDocument(
            # Reuse the id already shown to the client so GET /conversations
            # returns the same message_id the chat response carried.
            message_id=message_id or self._repo.generate_message_id(),
            role="assistant",
            content=content,
            language=language,
            created_at=datetime.now(timezone.utc),
            intent=intent,
            data_used=list(data_used or []),
            sources=list(sources or []),
        )
        return await self._repo.append_message(
            conversation_id=conversation_id, user_id=user_id, message=msg
        )

    @staticmethod
    def history_for_prompt(
        conversation: ConversationDocument | None,
        *,
        max_turns: int = MAX_HISTORY_TURNS,
    ) -> list[dict]:
        """Return prior turns as [{'role': ..., 'content': ...}, ...].

        Excludes the most recent user turn (which is the current question,
        already supplied by build_messages). Keeps the last `max_turns`
        user+assistant pairs.
        """
        if conversation is None:
            return []
        # Drop trailing user message if present (that's the current question).
        messages = list(conversation.messages)
        if messages and messages[-1].role == "user":
            messages = messages[:-1]
        # Keep at most 2*max_turns messages from the end.
        trimmed = messages[-(2 * max_turns):] if max_turns > 0 else []
        return [
            {"role": m.role, "content": m.content} for m in trimmed
        ]

    @staticmethod
    def derive_title(first_user_message: str) -> str:
        """Make a short title from the first user message."""
        text = " ".join(first_user_message.split())
        if len(text) <= 60:
            return text or "New conversation"
        return text[:57].rstrip() + "..."