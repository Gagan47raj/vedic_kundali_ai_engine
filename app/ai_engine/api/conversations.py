"""Conversation browsing endpoints.

All endpoints are authenticated and tenant-scoped. Cross-user access
returns 404 (not 403) to avoid leaking the existence of another user's
conversations.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.ai_engine.api.deps import get_conversation_repository
from app.ai_engine.exceptions import UnauthorizedProfileError
from app.ai_engine.memory.conversation_repository import ConversationRepository
from app.ai_engine.schemas.conversation import (
    ConversationDetailResponse,
    ConversationListResponse,
    ConversationSummaryResponse,
    MessageResponse,
)
from app.api.v1.deps import get_current_user_id

router = APIRouter()


@router.get(
    "/ai/conversations",
    response_model=ConversationListResponse,
    summary="List the authenticated user's conversations.",
)
async def list_conversations(
    user_id: str = Depends(get_current_user_id),
    repo: ConversationRepository = Depends(get_conversation_repository),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> ConversationListResponse:
    total, items = await repo.list_for_user(
        user_id=user_id, skip=skip, limit=limit
    )
    return ConversationListResponse(
        total=total,
        skip=skip,
        limit=limit,
        items=[
            ConversationSummaryResponse(
                conversation_id=c.conversation_id,
                profile_id=c.profile_id,
                title=c.title,
                message_count=c.message_count,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in items
        ],
    )


@router.get(
    "/ai/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Fetch one conversation with all messages.",
    responses={
        404: {"description": "Conversation not found or not owned."},
    },
)
async def get_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
    repo: ConversationRepository = Depends(get_conversation_repository),
) -> ConversationDetailResponse:
    doc = await repo.find_by_id(
        conversation_id=conversation_id, user_id=user_id
    )
    if doc is None:
        raise UnauthorizedProfileError(
            f"Conversation not found or not owned: {conversation_id}"
        )
    return ConversationDetailResponse(
        conversation_id=doc.conversation_id,
        profile_id=doc.profile_id,
        title=doc.title,
        messages=[
            MessageResponse(
                message_id=m.message_id,
                role=m.role,
                content=m.content,
                language=m.language,
                intent=m.intent,
                data_used=m.data_used,
                sources=m.sources,
                created_at=m.created_at,
            )
            for m in doc.messages
        ],
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.delete(
    "/ai/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Delete a conversation.",
    responses={
        404: {"description": "Conversation not found or not owned."},
    },
)
async def delete_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
    repo: ConversationRepository = Depends(get_conversation_repository),
) -> None:
    deleted = await repo.delete(
        conversation_id=conversation_id, user_id=user_id
    )
    if not deleted:
        raise UnauthorizedProfileError(
            f"Conversation not found or not owned: {conversation_id}"
        )