"""D3 Drekkana chart tests.

Test profile D3 placements (from Phase 3.12 golden snapshot):
- Sun: Scorpio 0.0785° (1st segment) -> Scorpio
- Moon: Aquarius 4.3848° (1st segment) -> Aquarius
- Mars: Sagittarius 28.8870° (3rd segment) -> Leo (9th from Sag)
- Mercury: Libra 28.1313° (3rd segment) -> Gemini (9th from Libra)
- Jupiter: Aries 3.0677° (1st segment) -> Aries
- Venus: Virgo 14.4038° (2nd segment) -> Capricorn (5th from Virgo)
- Saturn: Aries 19.0343° (2nd segment) -> Leo (5th from Aries)
- Rahu: Cancer 13.6118° (2nd segment) -> Scorpio (5th from Cancer)
- Ketu: Capricorn 13.6118° (2nd segment) -> Taurus (5th from Capricorn)
- Ascendant: Cancer 24.8370° (3rd segment) -> Pisces (9th from Cancer)
"""

import pytest

from app.domain.charts.divisional.d3 import (
    D3_SEGMENT_WIDTH,
    build_d3_chart,
    longitude_to_d3_sign,
)
from app.domain.charts.divisional.types import DivisionalChart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


ASC_LONGITUDE = 114.837027
POSITIONS = {
    Graha.SUN: PlanetPosition(210.078549, 0.0, 1.0, 1.007717),
    Graha.MOON: PlanetPosition(304.384765, 0.0, 1.0, 12.625949),
    Graha.MARS: PlanetPosition(268.887028, 0.0, 1.0, 0.757699),
    Graha.MERCURY: PlanetPosition(208.131337, 0.0, 1.0, -1.32388),
    Graha.JUPITER: PlanetPosition(3.067722, 0.0, 1.0, -0.10609),
    Graha.VENUS: PlanetPosition(164.403784, 0.0, 1.0, 1.096683),
    Graha.SATURN: PlanetPosition(19.034319, 0.0, 1.0, -0.078493),
    Graha.RAHU: PlanetPosition(103.611808, 0.0, 1.0, -0.052992),
    Graha.KETU: PlanetPosition(283.611808, 0.0, 1.0, -0.052992),
}


def _ascendant() -> AscendantResult:
    sign = longitude_to_sign(ASC_LONGITUDE)
    return AscendantResult(ASC_LONGITUDE, sign.sign_index, sign.degree_in_sign, 21.191046)


@pytest.fixture
def chart() -> DivisionalChart:
    return build_d3_chart(_ascendant(), POSITIONS)


class TestSegmentWidth:
    def test_segment_width(self) -> None:
        assert D3_SEGMENT_WIDTH == 10.0


class TestLongitudeToD3Sign:
    """Boundary tests for the D3 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        assert longitude_to_d3_sign(5.0) == 0  # Aries

    def test_aries_second_segment_is_leo(self) -> None:
        assert longitude_to_d3_sign(15.0) == 4  # Leo (5th from Aries)

    def test_aries_third_segment_is_sagittarius(self) -> None:
        assert longitude_to_d3_sign(25.0) == 8  # Sagittarius (9th from Aries)

    def test_taurus_first_segment_is_taurus(self) -> None:
        assert longitude_to_d3_sign(35.0) == 1  # Taurus

    def test_taurus_second_segment_is_virgo(self) -> None:
        assert longitude_to_d3_sign(45.0) == 5  # Virgo (5th from Taurus)

    def test_taurus_third_segment_is_capricorn(self) -> None:
        assert longitude_to_d3_sign(55.0) == 9  # Capricorn (9th from Taurus)

    def test_10_boundary_moves_to_second_segment(self) -> None:
        assert longitude_to_d3_sign(10.0) == 4  # Leo

    def test_9_999_still_first_segment(self) -> None:
        assert longitude_to_d3_sign(9.999) == 0  # Aries

    def test_20_boundary_moves_to_third_segment(self) -> None:
        assert longitude_to_d3_sign(20.0) == 8  # Sagittarius

    def test_19_999_still_second_segment(self) -> None:
        assert longitude_to_d3_sign(19.999) == 4  # Leo


class TestTestProfileD3:
    def test_sun_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_moon_in_aquarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 10
        assert p.divisional_sign_name == "Aquarius"

    def test_mars_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_mercury_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_jupiter_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_venus_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"

    def test_saturn_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_rahu_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_ketu_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"


class TestAscendantD3:
    def test_ascendant_in_pisces(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° is 3rd segment -> Pisces (9th from Cancer)."""
        assert chart.ascendant_sign_index == 11
        assert chart.ascendant_sign_name == "Pisces"


class TestSignPlanets:
    def test_mars_and_saturn_conjunct_in_leo(self, chart: DivisionalChart) -> None:
        leo = chart.sign_planets[4]
        assert set(leo) == {Graha.MARS, Graha.SATURN}

    def test_sun_and_rahu_conjunct_in_scorpio(self, chart: DivisionalChart) -> None:
        scorpio = chart.sign_planets[7]
        assert set(scorpio) == {Graha.SUN, Graha.RAHU}

    def test_no_empty_signs_included(self, chart: DivisionalChart) -> None:
        """sign_planets only includes signs with planets."""
        for planets in chart.sign_planets.values():
            assert len(planets) >= 1


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D3"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 3

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9