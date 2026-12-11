
"""Chart API routes (v1)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response
from app.services.pdf_service import generate_kundali_pdf

from app.api.v1.deps import get_chart_service, get_current_user_id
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

@router.get(
    "/{profile_id}/pdf",
    summary="Download Kundali PDF",
    description="Returns a printable PDF of the D1 chart.",
    responses={
        200: {"content": {"application/pdf": {}}},
        404: {"description": "Profile not found"},
    },
)
async def get_kundali_pdf(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ChartService, Depends(get_chart_service)],
) -> Response:
    """Generate and return a PDF for the D1 chart."""
    chart = await service.get_d1_chart(profile_id=profile_id, user_id=user_id)
    if chart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    pdf_bytes = generate_kundali_pdf(chart)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="kundali_{profile_id}.pdf"',
        },
    )
