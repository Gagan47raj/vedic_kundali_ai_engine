"""Build a ChartContext from existing API response schemas.

The builder is a pure function over already-fetched responses. It does
not call services and does not touch the database — the caller (Phase 2
tool registry) is responsible for fetching the responses via the existing
deterministic services, which enforce profile ownership.

This separation means Phase 1 can be tested with synthetic schema
instances, without a running MongoDB.
"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.ai_engine.exceptions import MissingChartDataError
from app.ai_engine.context.context_models import (
    AscendantContext,
    AspectContext,
    CalculationMetadata,
    ChartContext,
    CombustionContext,
    ConjunctionContext,
    CurrentDashaContext,
    CurrentTransitsContext,
    DataAvailability,
    DashaPeriodContext,
    DignityContext,
    HouseContext,
    NatalChartContext,
    PlanetContext,
    TransitReportContext,
)
from app.schemas.chart import D1ChartResponse
from app.schemas.dasha import ActiveDashaResponse, DashaPeriodResponse
from app.schemas.transit import TransitHousesResponse


class ContextBuilder:
    """Assemble a ChartContext from validated API responses."""

    def build(
        self,
        *,
        profile_timezone: str,
        d1: D1ChartResponse | None,
        active_dasha: ActiveDashaResponse | None = None,
        transit_houses: TransitHousesResponse | None = None,
        shadbala=None,
        avastha=None,
        vimsopaka_bala=None,
        bhavabala=None,
        yogas=None,
        doshas=None,
        divisional: dict | None = None,
        panchanga=None,
    ) -> ChartContext:
        """Combine responses into a ChartContext.

        Parameters
        ----------
        profile_timezone:
            IANA timezone name from the profile (e.g. "Asia/Kolkata").
        d1:
            Required. Raises MissingChartDataError if None.
        active_dasha, transit_houses:
            Optional. If None, the corresponding availability flag is False.

        Raises
        ------
        MissingChartDataError
            If d1 is None, or if profile_timezone is invalid.
        """
        if d1 is None:
            raise MissingChartDataError("D1 chart is required to build context.")

        tz = self._resolve_timezone(profile_timezone)
        generated_at = datetime.now(tz=tz)

        natal = self._build_natal(d1)
        dasha_ctx = (
            self._build_dasha(active_dasha) if active_dasha is not None else None
        )
        transits_ctx = (
            self._build_transits(transit_houses) if transit_houses is not None else None
        )

        data_used = ["D1"]
        if dasha_ctx is not None:
            data_used.append("ACTIVE_DASHA")
        if transits_ctx is not None:
            data_used.append("TRANSIT_HOUSES")

        analysis = None
        
        analysis_sources: list[str] = []
        if any(x is not None for x in (shadbala, avastha, vimsopaka_bala, bhavabala)):
            from app.ai_engine.context.context_models import (
                AvasthaContext,
                PlanetaryAnalysisContext,
                ShadbalaContext,
            )

            shadbala_ctx = None
            if shadbala is not None:
                shadbala_ctx = ShadbalaContext(
                    planets={
                        k: {
                            "sthana_bala": round(v.sthana_bala, 2),
                            "dig_bala": v.dig_bala,
                            "kala_bala": v.kala_bala,
                            "cheshta_bala": v.cheshta_bala,
                            "naisargika_bala": v.naisargika_bala,
                            "drik_bala": round(v.drik_bala, 2),
                            "total_rupas": round(v.total_rupas, 2),
                        }
                        for k, v in shadbala.planets.items()
                    }
                )

                data_used.append("SHADBALA")
                # analysis_sources.append("SHADBALA")

            avastha_ctx = None
            if avastha is not None:
                avastha_ctx = AvasthaContext(
                    planets={
                        k: {
                            "baladi": v.baladi.avastha,
                            "deepthadi": v.deepthadi.avastha,
                            "dignity": v.deepthadi.dignity_primary,
                        }
                        for k, v in avastha.planets.items()
                    }
                )
                data_used.append("AVASTHA")

                # analysis_sources.append("AVASTHA")

            vimsopaka_dump = None
            if vimsopaka_bala is not None:
                vimsopaka_dump = vimsopaka_bala.model_dump(mode="json")
                # analysis_sources.append("VIMSOPAKA_BALA")
                data_used.append("VIMSOPAKA_BALA")

            bhavabala_dump = None
            if bhavabala is not None:
                bhavabala_dump = bhavabala.model_dump(mode="json")
                # analysis_sources.append("BHAVABALA")
                data_used.append("BHAVABALA")

            analysis = PlanetaryAnalysisContext(
                shadbala=shadbala_ctx,
                avastha=avastha_ctx,
                vimsopaka_bala=vimsopaka_dump,
                bhavabala=bhavabala_dump,
            )
            # data_used.extend(analysis_sources)

        extras: dict[str, dict] = {}
        if yogas is not None:
            extras["yogas"] = {
                "total": yogas.total,
                "items": [
                    {
                        "name": y.name,
                        "category": y.category,
                        "planets": y.planets,
                        "strength": y.strength,
                        "description": y.description,
                    }
                    for y in yogas.yogas
                ],
            }
            data_used.append("YOGAS")
        if doshas is not None:
            extras["doshas"] = {
                "total": doshas.total,
                "items": [
                    {
                        "name": x.name,
                        "severity": x.severity,
                        "planets": x.planets,
                        "houses": x.houses,
                        "description": x.description,
                    }
                    for x in doshas.doshas
                ],
            }
            data_used.append("DOSHAS")
        for chart_type, dc in (divisional or {}).items():
            # Compact: sign per planet only, not raw longitudes.
            extras[chart_type] = {
                "ascendant": dc.ascendant_sign_name,
                "planets": {
                    g: p.divisional_sign_name for g, p in dc.placements.items()
                },
            }
            data_used.append(chart_type)
        if panchanga is not None:
            extras["panchanga"] = {
                "tithi": panchanga.tithi.tithi_name,
                "paksha": panchanga.tithi.paksha,
                "nakshatra": panchanga.nakshatra.nakshatra_name,
                "pada": panchanga.nakshatra.pada,
                "yoga": panchanga.yoga.yoga_name,
                "karana": panchanga.karana.karana_name,
                "vara": panchanga.vara.vara_name,
            }
            data_used.append("PANCHANGA")

        availability = DataAvailability(
            d1_available=True,
            dasha_available=dasha_ctx is not None,
            transits_available=transits_ctx is not None,
        )

        

        metadata = CalculationMetadata(
            generated_at=generated_at,
            timezone=profile_timezone,
            ayanamsa=d1.conventions_used.ayanamsa,
            house_system=d1.conventions_used.house_system,
            zodiac=d1.conventions_used.zodiac,
            node_type=d1.conventions_used.node_type,
        )

        return ChartContext(
            calculation_metadata=metadata,
            natal_chart=natal,
            current_dasha=dasha_ctx,
            current_transits=transits_ctx,
            planetary_analysis=analysis,
            data_availability=availability,
            data_used=data_used,
            extras=extras,
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_timezone(name: str) -> ZoneInfo:
        try:
            return ZoneInfo(name)
        except ZoneInfoNotFoundError as exc:
            raise MissingChartDataError(
                f"Unknown profile timezone: {name!r}"
            ) from exc

    @staticmethod
    def _build_natal(d1: D1ChartResponse) -> NatalChartContext:
        return NatalChartContext(
            ascendant=AscendantContext(
                sign_index=d1.ascendant.sign_index,
                sign_name=d1.ascendant.sign_name,
                degree_in_sign=d1.ascendant.degree_in_sign,
            ),
            planets={
                graha: PlanetContext(
                    graha=p.graha,
                    sign_index=p.sign_index,
                    sign_name=p.sign_name,
                    degree_in_sign=p.degree_in_sign,
                    house_number=p.house_number,
                    nakshatra_name=p.nakshatra_name,
                    pada=p.pada,
                    is_retrograde=p.is_retrograde,
                    dignity=DignityContext(
                        primary=p.dignity.primary,
                        is_exalted=p.dignity.is_exalted,
                        is_debilitated=p.dignity.is_debilitated,
                        is_own_sign=p.dignity.is_own_sign,
                        is_mool_trikona=p.dignity.is_mool_trikona,
                    ),
                    combustion=CombustionContext(
                        is_combust=p.combustion.is_combust,
                        reason=p.combustion.reason,
                    ),
                )
                for graha, p in d1.planets.items()
            },
            houses={
                num: HouseContext(
                    house_number=h.house_number,
                    sign_index=h.sign_index,
                    sign_name=h.sign_name,
                    house_lord=h.house_lord,
                    planets=list(h.planets),
                )
                for num, h in d1.houses.items()
            },
            conjunctions=[
                ConjunctionContext(
                    sign_index=c.sign_index,
                    sign_name=c.sign_name,
                    house_number=c.house_number,
                    planets=list(c.planets),
                    is_stellium=c.is_stellium,
                )
                for c in d1.conjunctions
            ],
            aspects=[
                AspectContext(
                    aspecting_planet=a.aspecting_planet,
                    aspect_type=a.aspect_type,
                    aspected_house=a.aspected_house,
                    aspected_sign_index=a.aspected_sign_index,
                    aspected_sign_name=a.aspected_sign_name,
                    aspected_planets=list(a.aspected_planets),
                )
                for a in d1.aspects
            ],
        )

    @staticmethod
    def _dasha_period(p: DashaPeriodResponse) -> DashaPeriodContext:
        return DashaPeriodContext(
            lord=p.lord,
            start_date=p.start_date,
            end_date=p.end_date,
            duration_years=p.duration_years,
            is_balance=p.is_balance,
        )

    def _build_dasha(self, d: ActiveDashaResponse) -> CurrentDashaContext:
        return CurrentDashaContext(
            query_datetime=d.query_datetime,
            mahadasha=self._dasha_period(d.mahadasha),
            antardasha=self._dasha_period(d.antardasha),
            pratyantardasha=self._dasha_period(d.pratyantardasha),
        )

    @staticmethod
    def _build_transits(t: TransitHousesResponse) -> CurrentTransitsContext:
        # Transit target_datetime arrives as a string. Parse to aware UTC.
        parsed = ContextBuilder._parse_transit_datetime(t.target_datetime)
        return CurrentTransitsContext(
            target_datetime=parsed,
            raw_target_datetime=t.target_datetime,
            natal_ascendant_sign_index=t.natal_ascendant_sign_index,
            reports=[
                TransitReportContext(
                    graha=r.graha,
                    natal_house=r.natal_house,
                    natal_sign_index=r.natal_sign_index,
                    transit_house=r.transit_house,
                    transit_sign_index=r.transit_sign_index,
                    transit_sign_name=r.transit_sign_name,
                    transit_sign_lord=r.transit_sign_lord,
                    house_lord=r.house_lord,
                )
                for r in t.reports
            ],
        )

    @staticmethod
    def _parse_transit_datetime(raw: str) -> datetime:
        """Parse an ISO-8601 string into an aware datetime.

        Accepts a trailing 'Z' and offsets. If the string has no offset,
        treat it as UTC (the transit service returns UTC per the API
        contract). Never return a naive datetime.
        """
        normalized = raw.replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise MissingChartDataError(
                f"Invalid transit target_datetime: {raw!r}"
            ) from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed