"""Yoga and dosha detection tools."""

from __future__ import annotations

from app.ai_engine.tools.errors import require_profile
from app.schemas.doshas import DoshasResponse
from app.schemas.yogas import YogasResponse
from app.services.chart_service import ChartService


async def get_yogas(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> YogasResponse:
    return require_profile(
        await chart_service.get_yogas(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_doshas(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> DoshasResponse:
    return require_profile(
        await chart_service.get_doshas(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )