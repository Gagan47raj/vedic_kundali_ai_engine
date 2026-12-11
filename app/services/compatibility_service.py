"""Compatibility service — orchestrates Ashtakoota calculation."""

from app.domain.ephemeris.adapter import sidereal_graha_positions
from app.domain.ephemeris.bridge import profile_to_julian_day
from app.domain.ephemeris.types import AscendantResult, Graha
from app.domain.veda.compatibility.ashtakoota import compute_ashtakoota
from app.domain.veda.compatibility.types import CompatibilityProfile
from app.domain.veda.nakshatra import longitude_to_nakshatra
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign
from app.schemas.compatibility import (
    AshtakootaRequest,
    AshtakootaResponse,
    BirthDataRequest,
)
from app.schemas.profile import ProfileCreateRequest, ProfileResponse
from app.services.profile_service import ProfileService


from app.domain.ephemeris.adapter import sidereal_ascendant
from app.domain.veda.compatibility.manglik import compute_manglik_pair
from app.schemas.compatibility import (
    ManglikPairResponse,
    ManglikStatusResponse,
)

from app.domain.veda.compatibility.report import compute_full_report
from app.schemas.compatibility import (
    AshtakootaResponse,
    CompatibilityReportResponse,
    ManglikPairResponse,
    ManglikStatusResponse,
)

class CompatibilityService:
    """Orchestrates compatibility calculation."""

    def __init__(self, profile_service: ProfileService) -> None:
        self._profile_service = profile_service

    async def compute_ashtakoota(
        self,
        *,
        user_id: str,
        request: AshtakootaRequest,
    ) -> AshtakootaResponse:
        """Compute Ashtakoota for the given pair."""
        bride = await self._resolve_profile(
            user_id=user_id,
            profile_id=request.bride_profile_id,
            birth_data=request.bride_birth_data,
            label="bride",
        )
        groom = await self._resolve_profile(
            user_id=user_id,
            profile_id=request.groom_profile_id,
            birth_data=request.groom_birth_data,
            label="groom",
        )

        result = compute_ashtakoota(bride, groom)

        return AshtakootaResponse(
            bride_name=bride.name,
            groom_name=groom.name,
            varna=result.varna,
            vashya=result.vashya,
            tara=result.tara,
            yoni=result.yoni,
            graha_maitri=result.graha_maitri,
            gana=result.gana,
            bhakoot=result.bhakoot,
            nadi=result.nadi,
            total=result.total,
        )

    async def _resolve_profile(
        self,
        *,
        user_id: str,
        profile_id: str | None,
        birth_data: BirthDataRequest | None,
        label: str,
    ) -> CompatibilityProfile:
        """Resolve a profile from either a profile ID or raw birth data."""
        if profile_id is not None:
            profile = await self._profile_service.get_profile(
                profile_id=profile_id, user_id=user_id
            )
            if profile is None:
                raise ValueError(f"{label} profile not found")
            return await self._from_profile(profile)

        if birth_data is not None:
            return await self._from_birth_data(birth_data)

        raise ValueError(f"{label} profile_id or birth_data is required")

    async def _from_profile(
        self, profile: ProfileResponse
    ) -> CompatibilityProfile:
        """Build CompatibilityProfile from a stored ProfileResponse."""
        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        moon = positions[Graha.MOON]
        return self._build_profile(profile.name, moon.longitude)

    async def _from_birth_data(
        self, data: BirthDataRequest
    ) -> CompatibilityProfile:
        """Build CompatibilityProfile from raw birth data."""
        from app.schemas.profile import ProfileCreateRequest
        from datetime import date, time
        from zoneinfo import ZoneInfo

        profile_create = ProfileCreateRequest(
            name=data.name,
            date_of_birth=date.fromisoformat(data.date_of_birth),
            time_of_birth=time.fromisoformat(data.time_of_birth),
            place_of_birth=data.place_of_birth,
            latitude=data.latitude,
            longitude=data.longitude,
            timezone=data.timezone,
        )

        # Compute UTC birth datetime
        tz = ZoneInfo(data.timezone)
        from datetime import datetime
        naive = datetime.combine(
            profile_create.date_of_birth, profile_create.time_of_birth
        )
        local = naive.replace(tzinfo=tz)
        utc = local.astimezone(ZoneInfo("UTC"))

        from app.domain.ephemeris.adapter import utc_datetime_to_jd
        jd = utc_datetime_to_jd(utc)
        positions = sidereal_graha_positions(jd)
        moon = positions[Graha.MOON]
        return self._build_profile(data.name, moon.longitude)

    def _build_profile(
        self, name: str, moon_longitude: float
    ) -> CompatibilityProfile:
        """Build CompatibilityProfile from a name and Moon longitude."""
        nak = longitude_to_nakshatra(moon_longitude)
        sign = longitude_to_sign(moon_longitude)
        return CompatibilityProfile(
            name=name,
            moon_longitude=moon_longitude,
            moon_nakshatra_index=nak.nakshatra_index,
            moon_nakshatra_name=nak.nakshatra_name,
            moon_nakshatra_pada=nak.pada,
            moon_nakshatra_lord=nak.lord,
            moon_sign_index=sign.sign_index,
            moon_sign_name=sign.sign_name,
            moon_sign_lord=SIGN_LORDS[sign.sign_index],
        )

    async def compute_manglik(
        self,
        *,
        user_id: str,
        request: AshtakootaRequest,
    ) -> ManglikPairResponse:
        """Compute Manglik compatibility for a pair."""
        bride_profile, bride_positions, bride_asc = await self._resolve_full_profile(
            user_id=user_id,
            profile_id=request.bride_profile_id,
            birth_data=request.bride_birth_data,
            label="bride",
        )
        groom_profile, groom_positions, groom_asc = await self._resolve_full_profile(
            user_id=user_id,
            profile_id=request.groom_profile_id,
            birth_data=request.groom_birth_data,
            label="groom",
        )

        result = compute_manglik_pair(
            bride=bride_profile,
            groom=groom_profile,
            bride_positions=bride_positions,
            groom_positions=groom_positions,
            bride_ascendant=bride_asc,
            groom_ascendant=groom_asc,
        )

        return ManglikPairResponse(
            bride_name=bride_profile.name,
            groom_name=groom_profile.name,
            bride_status=ManglikStatusResponse(
                is_manglik=result.bride_status.is_manglik,
                severity=result.bride_status.severity,
                house=result.bride_status.house,
                description=result.bride_status.description,
            ),
            groom_status=ManglikStatusResponse(
                is_manglik=result.groom_status.is_manglik,
                severity=result.groom_status.severity,
                house=result.groom_status.house,
                description=result.groom_status.description,
            ),
            compatibility=result.compatibility,
            recommendation=result.recommendation,
        )


    async def _resolve_full_profile(
        self,
        *,
        user_id: str,
        profile_id: str | None,
        birth_data: BirthDataRequest | None,
        label: str,
    ) -> tuple[CompatibilityProfile, dict, "AscendantResult"]:
        """Resolve a profile with full natal data (positions + Ascendant)."""
        if profile_id is not None:
            profile = await self._profile_service.get_profile(
                profile_id=profile_id, user_id=user_id
            )
            if profile is None:
                raise ValueError(f"{label} profile not found")
            jd = profile_to_julian_day(profile)
            positions = sidereal_graha_positions(jd)
            asc = sidereal_ascendant(jd, profile.latitude, profile.longitude)
            moon = positions[Graha.MOON]
            return (
                self._build_profile(profile.name, moon.longitude),
                positions,
                asc,
            )

        if birth_data is not None:
            # Similar to _from_birth_data but returns positions and asc
            from app.schemas.profile import ProfileCreateRequest
            from datetime import date, time, datetime
            from zoneinfo import ZoneInfo
            from app.domain.ephemeris.adapter import utc_datetime_to_jd

            profile_create = ProfileCreateRequest(
                name=birth_data.name,
                date_of_birth=date.fromisoformat(birth_data.date_of_birth),
                time_of_birth=time.fromisoformat(birth_data.time_of_birth),
                place_of_birth=birth_data.place_of_birth,
                latitude=birth_data.latitude,
                longitude=birth_data.longitude,
                timezone=birth_data.timezone,
            )
            tz = ZoneInfo(birth_data.timezone)
            naive = datetime.combine(
                profile_create.date_of_birth, profile_create.time_of_birth
            )
            utc = naive.replace(tzinfo=tz).astimezone(ZoneInfo("UTC"))
            jd = utc_datetime_to_jd(utc)
            positions = sidereal_graha_positions(jd)
            asc = sidereal_ascendant(jd, birth_data.latitude, birth_data.longitude)
            moon = positions[Graha.MOON]
            return (self._build_profile(birth_data.name, moon.longitude), positions, asc)

        raise ValueError(f"{label} profile_id or birth_data is required")

    async def get_full_report(
        self,
        *,
        user_id: str,
        request: AshtakootaRequest,
    ) -> CompatibilityReportResponse:
        """Compute the full compatibility report for a pair."""
        bride, bride_positions, bride_asc = await self._resolve_full_profile(
            user_id=user_id,
            profile_id=request.bride_profile_id,
            birth_data=request.bride_birth_data,
            label="bride",
        )
        groom, groom_positions, groom_asc = await self._resolve_full_profile(
            user_id=user_id,
            profile_id=request.groom_profile_id,
            birth_data=request.groom_birth_data,
            label="groom",
        )

        report = compute_full_report(
            bride=bride,
            groom=groom,
            bride_positions=bride_positions,
            groom_positions=groom_positions,
            bride_ascendant=bride_asc,
            groom_ascendant=groom_asc,
        )

        return CompatibilityReportResponse(
            bride_name=report.bride_name,
            groom_name=report.groom_name,
            ashtakoota=AshtakootaResponse(
                bride_name=report.bride_name,
                groom_name=report.groom_name,
                varna=report.ashtakoota.varna,
                vashya=report.ashtakoota.vashya,
                tara=report.ashtakoota.tara,
                yoni=report.ashtakoota.yoni,
                graha_maitri=report.ashtakoota.graha_maitri,
                gana=report.ashtakoota.gana,
                bhakoot=report.ashtakoota.bhakoot,
                nadi=report.ashtakoota.nadi,
                total=report.ashtakoota.total,
            ),
            manglik=ManglikPairResponse(
                bride_name=report.bride_name,
                groom_name=report.groom_name,
                bride_status=ManglikStatusResponse(
                    is_manglik=report.manglik.bride_status.is_manglik,
                    severity=report.manglik.bride_status.severity,
                    house=report.manglik.bride_status.house,
                    description=report.manglik.bride_status.description,
                ),
                groom_status=ManglikStatusResponse(
                    is_manglik=report.manglik.groom_status.is_manglik,
                    severity=report.manglik.groom_status.severity,
                    house=report.manglik.groom_status.house,
                    description=report.manglik.groom_status.description,
                ),
                compatibility=report.manglik.compatibility,
                recommendation=report.manglik.recommendation,
            ),
            overall_verdict=report.overall_verdict,
            recommendation=report.recommendation,
        )
