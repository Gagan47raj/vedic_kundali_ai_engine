"""FastAPI routers for the AI engine."""

from app.ai_engine.api.chat import router as chat_router

__all__ = ["chat_router"]