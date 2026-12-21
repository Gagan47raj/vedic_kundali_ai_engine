"""Chart API routes (v1)."""

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response
from starlette.concurrency import run_in_threadpool

from app.services.pdf_service import generate_kundali_pdf

from app.api.v1.deps import (
    get_chart_service,
    get_current_user_id,
    get_dasha_service,
    get_profile_service,
)
from app.domain.charts.divisional.registry import SUPPORTED_CHART_TYPES
from app.schemas.avastha import AvasthaResponse
from app.schemas.ashtakavarga import (
    SarvashtakavargaResponse,
    ShodhyaPindaResponse,
    ShodhanaResponse,
)
from app.schemas.bhavabala import BhavabalaResponse
from app.schemas.chart import D1ChartResponse
from app.schemas.divisional import DivisionalChartResponse
from app.schemas.doshas import DoshasResponse
from app.schemas.panchanga import PanchangaResponse
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse
from app.schemas.yogas import YogasResponse
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService
from app.services.transit_service import TransitService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/charts", tags=["charts"])


@router.get(
    "/{profile_id}/d1",
    response_model=D1ChartResponse,
)
async def get_d1_chart(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> D1ChartResponse:
    """Calculate and return the D1 (Rashi) chart for a profile."""
    chart = await service.get_d1_chart(
        profile_id=profile_id,
        user_id=user_id,
    )

    if chart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return chart


@router.get(
    "/{profile_id}/avastha",
    response_model=AvasthaResponse,
)
async def get_avastha(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> AvasthaResponse:
    """Return Avastha for a profile."""
    result = await service.get_avastha(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/ashtakavarga/sav",
    response_model=SarvashtakavargaResponse,
)
async def get_ashtakavarga_sav(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> SarvashtakavargaResponse:
    """Return Sarvashtakavarga for a profile."""
    result = await service.get_ashtakavarga_sav(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/ashtakavarga/shodhana",
    response_model=ShodhanaResponse,
)
async def get_ashtakavarga_shodhana(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> ShodhanaResponse:
    """Return Shodhana-reduced BAVs for a profile."""
    result = await service.get_ashtakavarga_shodhana(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/ashtakavarga/shodhya-pinda",
    response_model=ShodhyaPindaResponse,
)
async def get_shodhya_pinda(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> ShodhyaPindaResponse:
    """Return Shodhya Pinda for a profile."""
    result = await service.get_shodhya_pinda(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/shadbala",
    response_model=ShadbalaResponse,
)
async def get_shadbala(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> ShadbalaResponse:
    """Return Shadbala for a profile."""
    result = await service.get_shadbala(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/bhavabala",
    response_model=BhavabalaResponse,
)
async def get_bhavabala(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> BhavabalaResponse:
    """Return Bhavabala for a profile."""
    result = await service.get_bhavabala(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/vimsopaka-bala",
    response_model=VimsopakaBalaResponse,
)
async def get_vimsopaka_bala(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> VimsopakaBalaResponse:
    """Return Vimsopaka Bala for a profile."""
    result = await service.get_vimsopaka_bala(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/yogas",
    response_model=YogasResponse,
)
async def get_yogas(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> YogasResponse:
    """Return all detected Yogas for a profile."""
    result = await service.get_yogas(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/doshas",
    response_model=DoshasResponse,
)
async def get_doshas(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> DoshasResponse:
    """Return all detected Doshas for a profile."""
    result = await service.get_doshas(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


@router.get(
    "/{profile_id}/panchanga",
    response_model=PanchangaResponse,
)
async def get_panchanga(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> PanchangaResponse:
    """Return Panchanga for a profile's birth moment."""
    result = await service.get_panchanga(
        profile_id=profile_id,
        user_id=user_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result


def validate_chart_type(chart_type: str) -> str:
    """Validate the requested divisional chart type."""
    normalized = chart_type.lower()

    if normalized not in SUPPORTED_CHART_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported chart type: {chart_type}. "
                f"Supported types: {', '.join(SUPPORTED_CHART_TYPES)}"
            ),
        )

    return normalized


@router.get(
    "/{profile_id}/divisional/{chart_type}",
    response_model=DivisionalChartResponse,
    summary="Get a divisional chart",
    description=(
        "Returns a divisional chart (D2, D3, D4, D7, D9, D10, D12, "
        "D16, D20, D24, D27, D30, D40, D45, D60) for a profile."
    ),
    responses={
        400: {"description": "Unsupported chart type"},
        404: {"description": "Profile not found"},
    },
)
async def get_divisional_chart(
    profile_id: str,
    chart_type: Annotated[str, Depends(validate_chart_type)],
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> DivisionalChartResponse:
    """Return a calculated divisional chart."""
    try:
        result = await service.get_divisional_chart(
            profile_id=profile_id,
            user_id=user_id,
            chart_type=chart_type,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    return result

async def _optional(label: str, awaitable):
    """Await one report section; log and return None if it fails.

    One broken calculation must not stop the whole PDF - the generator
    simply leaves that section out.
    """
    try:
        return await awaitable
    except Exception:  # noqa: BLE001
        logger.exception("PDF data source %r failed; section skipped", label)
        return None


def _pdf_filename(name: str, profile_id: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")[:40]
    return f"kundali_{slug or profile_id}.pdf"


@router.get(
    "/{profile_id}/pdf",
    summary="Download complete Kundali PDF",
    description=(
        "Returns a printable PDF with the full report: birth details, "
        "panchanga, D1 (north + south), planets, dignity, avastha, houses, "
        "bhavabala, aspects, yogas, doshas, shadbala, vimsopaka, "
        "ashtakavarga (SAV/BAV/shodhana/shodhya pinda), all divisional "
        "charts, Vimshottari dasha and a current transit snapshot."
    ),
    responses={
        200: {"content": {"application/pdf": {}}},
        404: {"description": "Profile not found"},
    },
)
async def get_kundali_pdf(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
    dasha_service: Annotated[DashaService, Depends(get_dasha_service)],
) -> Response:
    """Generate and return the complete PDF report."""
    profile = await profile_service.get_profile(
        profile_id=profile_id, user_id=user_id
    )
    chart = await service.get_d1_chart(profile_id=profile_id, user_id=user_id)
    if profile is None or chart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

    now = datetime.now(timezone.utc)
    ids = {"profile_id": profile_id, "user_id": user_id}
    transit_service = TransitService(profile_service)

    divisional_types = list(SUPPORTED_CHART_TYPES)

    async def _transit_positions():
        return transit_service.get_positions(target_datetime=now)

    (
        vimsopaka, shadbala, sav, shodhya, shodhana, avastha, bhavabala,
        yogas, doshas, panchanga, dasha_tree,
        t_positions, t_houses, t_conjunctions,
        *divisional_results,
    ) = await asyncio.gather(
        _optional("vimsopaka", service.get_vimsopaka_bala(**ids)),
        _optional("shadbala", service.get_shadbala(**ids)),
        _optional("sav", service.get_ashtakavarga_sav(**ids)),
        _optional("shodhya", service.get_shodhya_pinda(**ids)),
        _optional("shodhana", service.get_ashtakavarga_shodhana(**ids)),
        _optional("avastha", service.get_avastha(**ids)),
        _optional("bhavabala", service.get_bhavabala(**ids)),
        _optional("yogas", service.get_yogas(**ids)),
        _optional("doshas", service.get_doshas(**ids)),
        _optional("panchanga", service.get_panchanga(**ids)),
        _optional("dasha", dasha_service.get_dasha_tree(**ids)),
        _optional("transit_positions", _transit_positions()),
        _optional(
            "transit_houses",
            transit_service.get_transit_houses(target_datetime=now, **ids),
        ),
        _optional(
            "transit_conjunctions",
            transit_service.get_transit_conjunctions(target_datetime=now, **ids),
        ),
        *[
            _optional(
                f"divisional_{ct}",
                service.get_divisional_chart(chart_type=ct, **ids),
            )
            for ct in divisional_types
        ],
    )

    divisional = {
        ct: result
        for ct, result in zip(divisional_types, divisional_results)
        if result is not None
    }

    # ReportLab is CPU-bound and synchronous: keep it off the event loop.
    pdf_bytes = await run_in_threadpool(
        generate_kundali_pdf,
        chart,
        vimsopaka,
        shadbala,
        sav,
        shodhya,
        profile=profile,
        panchanga=panchanga,
        avastha=avastha,
        bhavabala=bhavabala,
        yogas=yogas,
        doshas=doshas,
        shodhana=shodhana,
        divisional=divisional,
        dasha_tree=dasha_tree,
        transit_positions=t_positions,
        transit_houses=t_houses,
        transit_conjunctions=t_conjunctions,
        generated_at=now,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_pdf_filename(profile.name, profile_id)}"'
            ),
        },
    )