# app/api/v1/router.py
from fastapi import APIRouter

from app.api.v1 import (
    charts, compatibility, cosmic, dasha, health, kundali, profiles, transits,
)
from app.ai_engine.api.chat import router as ai_chat_router

__all__ = ["api_router", "root_router"]

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(profiles.router, tags=["profiles"])
api_router.include_router(kundali.router, tags=["kundali"])
api_router.include_router(charts.router, tags=["charts"])
api_router.include_router(dasha.router, tags=["dasha"])
api_router.include_router(transits.router, tags=["transits"])
api_router.include_router(compatibility.router, tags=["compatibility"])
api_router.include_router(cosmic.router, tags=["cosmic"])

# AI engine routes (Phase 3c).
api_router.include_router(ai_chat_router, tags=["ai"])