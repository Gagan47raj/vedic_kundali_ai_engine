"""Planetary analysis tools: strength, avastha, panchanga, ashtakavarga.

Return types are the real response schemas from app.schemas.*. Tools
still validate ownership via the service layer; this module adds no
new behaviour, only precise annotations.
"""

from __future__ import annotations

from app.ai_engine.tools.errors import require_profile
from app.schemas.ashtakavarga import SarvashtakavargaResponse
from app.schemas.avastha import AvasthaResponse
from app.schemas.bhavabala import BhavabalaResponse
from app.schemas.panchanga import PanchangaResponse
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse
from app.services.chart_service import ChartService


async def get_shadbala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> ShadbalaResponse:
    return require_profile(
        await chart_service.get_shadbala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_bhavabala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> BhavabalaResponse:
    return require_profile(
        await chart_service.get_bhavabala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_vimsopaka_bala(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> VimsopakaBalaResponse:
    return require_profile(
        await chart_service.get_vimsopaka_bala(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_avastha(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> AvasthaResponse:
    return require_profile(
        await chart_service.get_avastha(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_panchanga(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> PanchangaResponse:
    return require_profile(
        await chart_service.get_panchanga(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )


async def get_ashtakavarga(
    *, chart_service: ChartService, profile_id: str, user_id: str
) -> SarvashtakavargaResponse:
    return require_profile(
        await chart_service.get_ashtakavarga_sav(
            profile_id=profile_id, user_id=user_id
        ),
        profile_id=profile_id,
    )