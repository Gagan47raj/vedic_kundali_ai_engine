"""Planetary analysis tools: strength, avastha, panchanga, ashtakavarga."""

from __future__ import annotations

from typing import Any

from app.ai_engine.tools.errors import require_profile
from app.services.chart_service import ChartService


async def get_shadbala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_shadbala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_bhavabala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_bhavabala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_vimsopaka_bala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_vimsopaka_bala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_avastha(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_avastha(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_panchanga(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_panchanga(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_ashtakavarga(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> Any:
    return require_profile(
        await chart_service.get_ashtakavarga_sav(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )