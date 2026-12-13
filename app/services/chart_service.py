"""Chart service: orchestrates profile loading, ephemeris calculation,
and D1 chart construction.

The service layer sits between the API router and the domain engine.
It handles tenant isolation (via ProfileService), ephemeris calls,
and response serialization. It does not contain calculation logic.
"""

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.serialization import chart_to_response
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    sidereal_ascendant,
    sidereal_graha_positions,
)

from app.domain.veda.yogas.yogas import detect_all_yogas
from app.schemas.yogas import YogaResponse, YogasResponse

from app.domain.veda.doshas.doshas import detect_all_doshas
from app.schemas.doshas import DoshaResponse, DoshasResponse

from app.domain.ephemeris.retrograde import classify_all_retrograde
from app.domain.ephemeris.bridge import profile_to_julian_day
from app.domain.ephemeris.types import Graha
from app.domain.veda.ashtakavarga.bhinnashtakavarga import compute_all_bhinnashtakavarga
from app.schemas.chart import D1ChartResponse
from app.schemas.profile import ProfileResponse
from app.services.profile_service import ProfileService
from app.domain.veda.yogas.yogas import detect_all_yogas
from app.schemas.yogas import YogaResponse, YogasResponse
from app.domain.ephemeris.types import AscendantResult, Graha
from app.domain.veda.ashtakavarga.sarvashtakavarga import (
    compute_sarvashtakavarga,
)
from app.schemas.ashtakavarga import SarvashtakavargaResponse
from app.domain.ephemeris.adapter import sidereal_ascendant
from app.schemas.ashtakavarga import SarvashtakavargaResponse
from app.domain.veda.ashtakavarga.shodhana import apply_shodhana
from app.schemas.ashtakavarga import ShodhanaPlanetResponse, ShodhanaResponse
from app.domain.veda.ashtakavarga.shodhya_pinda import (
    compute_all_shodhya_pinda,
)
from app.schemas.ashtakavarga import (
    ShodhyaPindaPlanetResponse,
    ShodhyaPindaResponse,
)

from app.domain.veda.shadbala.shadbala import compute_shadbala
from app.schemas.shadbala import ShadbalaPlanetResponse, ShadbalaResponse

from app.domain.veda.bhavabala.bhavabala import compute_all_bhavabala
from app.schemas.bhavabala import BhavabalaHouseResponse, BhavabalaResponse

from app.domain.veda.vimsopaka_bala.vimsopaka_bala import (
    compute_all_vimsopaka_bala,
)
from app.schemas.vimsopaka_bala import (
    VimsopakaBalaResponse,
    VimsopakaPlanetResponse,
)

from app.domain.veda.avastha.avastha import compute_all_avastha
from app.schemas.avastha import (
    AvasthaPlanetResponse,
    AvasthaResponse,
    BaladiAvasthaResponse,
    DeepthadiAvasthaResponse,
)

from app.domain.veda.panchanga.panchanga import compute_panchanga
from app.schemas.panchanga import (
    KaranaResponse,
    NakshatraResponse,
    PanchangaResponse,
    TithiResponse,
    VaraResponse,
    YogaResponse as PanchangaYogaResponse,
)

from app.domain.charts.divisional.registry import get_builder
from app.schemas.divisional import (
    DivisionalChartResponse,
    DivisionalPlacementResponse,
)



class ChartService:
    """Orchestrates chart calculation for a profile."""

    def __init__(self, profile_service: ProfileService) -> None:
        self._profile_service = profile_service

    async def get_divisional_chart(
        self,
        *,
        profile_id: str,
        user_id: str,
        chart_type: str,
    ) -> DivisionalChartResponse | None:
        """Build a divisional chart for a profile.

        Returns None if the profile is not found or the chart type is
        unsupported (the caller should raise 400 for unsupported types
        and 404 for missing profiles).
        """
        builder = get_builder(chart_type)
        if builder is None:
            raise ValueError(f"Unsupported chart type: {chart_type}")

        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        chart = builder(asc, positions)

        return DivisionalChartResponse(
            profile_id=profile.id,
            chart_type=chart.chart_type,
            division=chart.division,
            ascendant_sign_index=chart.ascendant_sign_index,
            ascendant_sign_name=chart.ascendant_sign_name,
            placements={
                graha.name: DivisionalPlacementResponse(
                    graha=p.graha.name,
                    source_longitude=p.source_longitude,
                    source_sign_index=p.source_sign_index,
                    source_degree=p.source_degree,
                    divisional_sign_index=p.divisional_sign_index,
                    divisional_sign_name=p.divisional_sign_name,
                )
                for graha, p in chart.placements.items()
            },
            sign_planets={
                sign_idx: [g.name for g in planets]
                for sign_idx, planets in chart.sign_planets.items()
            },
        )


    async def get_d1_chart(
        self,
        *,
        profile_id: str,
        user_id: str,
        config: AstrologyConfig | None = None,
    ) -> D1ChartResponse | None:
        """Calculate and serialize the D1 chart for a profile.

        Returns None if the profile does not exist or belongs to
        another user (tenant isolation enforced by ProfileService).
        """
        profile: ProfileResponse | None = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        if config is None:
            config = AstrologyConfig()

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd, config)
        ascendant = sidereal_ascendant(
            jd, profile.latitude, profile.longitude
        )
        retrogrades = {
            graha: status.is_retrograde
            for graha, status in classify_all_retrograde(positions).items()
        }

        chart = build_d1_chart(ascendant, positions, retrogrades)
        return chart_to_response(chart, profile_id=profile.id, config=config)

    async def get_ashtakavarga_sav(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> SarvashtakavargaResponse | None:
        """Compute Sarvashtakavarga for a profile.

        Returns None if the profile does not exist or belongs to another
        user (tenant isolation).
        """
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        sav = compute_sarvashtakavarga(positions, asc)

        return SarvashtakavargaResponse(
            profile_id=profile.id,
            bindus=list(sav.bindus),
            total=sav.total,
            sign_totals=sav.sign_totals,
        )

    async def get_ashtakavarga_shodhana(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> ShodhanaResponse | None:
        """Compute Shodhana for all seven BAVs of a profile."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        bavs = compute_all_bhinnashtakavarga(positions, asc)
        planets = {}
        for planet, bav in bavs.items():
            result = apply_shodhana(bav)
            planets[planet.name] = {
                "original_bindus": list(result.original_bindus),
                "trikona_bindus": list(result.trikona_bindus),
                "ekadhipatya_bindus": list(result.ekadhipatya_bindus),
            }

        return ShodhanaResponse(
            profile_id=profile.id,
            planets=planets,
        )

    async def get_shodhya_pinda(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> ShodhyaPindaResponse | None:
        """Compute Shodhya Pinda for all seven planets."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        bavs = compute_all_bhinnashtakavarga(positions, asc)
        shodhana_results = {
            planet: apply_shodhana(bav) for planet, bav in bavs.items()
        }
        shodhya_results = compute_all_shodhya_pinda(shodhana_results)

        return ShodhyaPindaResponse(
            profile_id=profile.id,
            planets={
                planet.name: ShodhyaPindaPlanetResponse(
                    shodhya_pinda=result.shodhya_pinda,
                    reduced_bindus=list(result.reduced_bindus),
                    rasi_gunakara_products=list(result.rasi_gunakara_products),
                )
                for planet, result in shodhya_results.items()
            },
        )


    async def get_shadbala(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> ShadbalaResponse | None:
        """Compute Shadbala for all seven planets."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        planets = {}
        for planet in (
            Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
            Graha.JUPITER, Graha.VENUS, Graha.SATURN,
        ):
            result = compute_shadbala(planet, positions[planet], asc)
            planets[planet.name] = ShadbalaPlanetResponse(
                sthana_bala=result.sthana_bala,
                dig_bala=result.dig_bala,
                kala_bala=result.kala_bala,
                cheshta_bala=result.cheshta_bala,
                naisargika_bala=result.naisargika_bala,
                drik_bala=result.drik_bala,
                total_rupas=result.total_rupas,
            )

        return ShadbalaResponse(
            profile_id=profile.id,
            planets=planets,
        )

    async def get_bhavabala(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> BhavabalaResponse | None:
        """Compute Bhavabala for all 12 houses."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        results = compute_all_bhavabala(positions, asc)

        return BhavabalaResponse(
            profile_id=profile.id,
            houses={
                h: BhavabalaHouseResponse(
                    house_number=result.house_number,
                    sign_index=result.sign_index,
                    sign_name=result.sign_name,
                    house_lord=result.house_lord,
                    bhavadhipati_bala=result.bhavadhipati_bala,
                    bhava_yuti_bala=result.bhava_yuti_bala,
                    bhava_drishti_bala=result.bhava_drishti_bala,
                    total_rupas=result.total_rupas,
                )
                for h, result in results.items()
            },
        )

    async def get_vimsopaka_bala(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> VimsopakaBalaResponse | None:
        """Compute Vimsopaka Bala for all seven planets."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)

        results = compute_all_vimsopaka_bala(positions)

        return VimsopakaBalaResponse(
            profile_id=profile.id,
            planets={
                planet.name: VimsopakaPlanetResponse(
                    d1_score=result.d1_score,
                    d2_score=result.d2_score,
                    d3_score=result.d3_score,
                    d9_score=result.d9_score,
                    d12_score=result.d12_score,
                    d30_score=result.d30_score,
                    total_score=result.total_score,
                )
                for planet, result in results.items()
            },
        )

    async def get_avastha(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> AvasthaResponse | None:
        """Compute Avastha for all seven planets."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)

        results = compute_all_avastha(positions)

        return AvasthaResponse(
            profile_id=profile.id,
            planets={
                planet.name: AvasthaPlanetResponse(
                    baladi=BaladiAvasthaResponse(
                        avastha=result.baladi.avastha,
                        degree_in_sign=result.baladi.degree_in_sign,
                        is_odd_sign=result.baladi.is_odd_sign,
                    ),
                    deepthadi=DeepthadiAvasthaResponse(
                        avastha=result.deepthadi.avastha,
                        dignity_primary=result.deepthadi.dignity_primary,
                    ),
                )
                for planet, result in results.items()
            },
        )

    async def get_yogas(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> YogasResponse | None:
        """Detect all Yogas for a profile."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        yogas = detect_all_yogas(positions, asc)

        return YogasResponse(
            profile_id=profile.id,
            total=len(yogas),
            yogas=[
                YogaResponse(
                    name=y.name,
                    category=y.category,
                    planets=[p.name for p in y.planets],
                    description=y.description,
                    strength=y.strength,
                )
                for y in yogas
            ],
        )

    async def get_doshas(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> DoshasResponse | None:
        """Detect all Doshas for a profile."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)

        doshas = detect_all_doshas(positions, asc)

        return DoshasResponse(
            profile_id=profile.id,
            total=len(doshas),
            doshas=[
                DoshaResponse(
                    name=d.name,
                    severity=d.severity,
                    planets=[p.name for p in d.planets],
                    houses=list(d.houses),
                    description=d.description,
                )
                for d in doshas
            ],
        )

    async def get_panchanga(
        self,
        *,
        profile_id: str,
        user_id: str,
    ) -> PanchangaResponse | None:
        """Compute Panchanga for a profile's birth moment."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)

        panchanga = compute_panchanga(
            sun_longitude=positions[Graha.SUN].longitude,
            moon_longitude=positions[Graha.MOON].longitude,
            dt=profile.utc_birth_datetime,
        )

        return PanchangaResponse(
            profile_id=profile.id,
            datetime=profile.utc_birth_datetime.isoformat(),
            tithi=TithiResponse(
                tithi_number=panchanga.tithi.tithi_number,
                tithi_name=panchanga.tithi.tithi_name,
                paksha=panchanga.tithi.paksha,
                fraction_elapsed=panchanga.tithi.fraction_elapsed,
            ),
            nakshatra=NakshatraResponse(
                nakshatra_index=panchanga.nakshatra.nakshatra_index,
                nakshatra_name=panchanga.nakshatra.nakshatra_name,
                pada=panchanga.nakshatra.pada,
                lord=panchanga.nakshatra.lord,
            ),
            yoga=PanchangaYogaResponse(
                yoga_number=panchanga.yoga.yoga_number,
                yoga_name=panchanga.yoga.yoga_name,
                fraction_elapsed=panchanga.yoga.fraction_elapsed,
            ),
            karana=KaranaResponse(
                karana_number=panchanga.karana.karana_number,
                karana_name=panchanga.karana.karana_name,
                is_movable=panchanga.karana.is_movable,
            ),
            vara=VaraResponse(
                vara_number=panchanga.vara.vara_number,
                vara_name=panchanga.vara.vara_name,
                ruling_planet=panchanga.vara.ruling_planet,
            ),
        )