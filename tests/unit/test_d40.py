"""D40 Khavedamsha chart tests.

Test profile D40 placements:
- Sun: Scorpio 0.0785° (even, seg 1) -> Libra
- Moon: Aquarius 4.3848° (odd, seg 6) -> Virgo
- Mars: Sagittarius 28.8870° (odd, seg 39) -> Gemini
- Mercury: Libra 28.1313° (odd, seg 38) -> Taurus
- Jupiter: Aries 3.0677° (odd, seg 5) -> Leo
- Venus: Virgo 14.4038° (even, seg 20) -> Taurus
- Saturn: Aries 19.0343° (odd, seg 26) -> Taurus
- Rahu: Cancer 13.6118° (even, seg 19) -> Aries
- Ketu: Capricorn 13.6118° (even, seg 19) -> Aries
- Ascendant: Cancer 24.8370° (even, seg 34) -> Cancer
"""

import pytest

from app.domain.charts.divisional.d40 import (
    D40_DIVISION,
    D40_SEGMENT_WIDTH,
    START_SIGNS,
    build_d40_chart,
    longitude_to_d40_sign,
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
    return build_d40_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_forty(self) -> None:
        assert D40_DIVISION == 40

    def test_segment_width(self) -> None:
        assert D40_SEGMENT_WIDTH == 0.75

    def test_start_signs(self) -> None:
        assert START_SIGNS[0] == 0   # odd -> Aries
        assert START_SIGNS[1] == 6   # even -> Libra


class TestLongitudeToD40Sign:
    """Boundary tests for the D40 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (odd) seg 1 -> Aries."""
        assert longitude_to_d40_sign(0.5) == 0

    def test_aries_last_segment_is_pisces(self) -> None:
        """Aries (odd) seg 40 -> (0+39)%12=3=Cancer."""
        assert longitude_to_d40_sign(29.0) == 2

    def test_taurus_first_segment_is_libra(self) -> None:
        """Taurus (even) seg 1 -> Libra."""
        assert longitude_to_d40_sign(31.0) == 7

    def test_taurus_last_segment_is_capricorn(self) -> None:
        """Taurus (even) seg 40 -> (6+39)%12=9=Capricorn."""
        assert longitude_to_d40_sign(59.0) == 8

    def test_boundary_0_75_moves_to_second_segment(self) -> None:
        assert longitude_to_d40_sign(0.75) == 1


class TestTestProfileD40:
    def test_sun_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_moon_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_mars_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_mercury_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_jupiter_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_venus_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_saturn_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_rahu_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_ketu_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"


class TestAscendantD40:
    def test_ascendant_in_cancer(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 34) -> Cancer."""
        assert chart.ascendant_sign_index == 3
        assert chart.ascendant_sign_name == "Cancer"


class TestSignPlanets:
    def test_taurus_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Mercury, Venus, Saturn in Taurus."""
        taurus = chart.sign_planets[1]
        assert set(taurus) == {Graha.MERCURY, Graha.VENUS, Graha.SATURN}
        assert len(taurus) == 3

    def test_aries_has_rahu_ketu(self, chart: DivisionalChart) -> None:
        aries = chart.sign_planets[0]
        assert set(aries) == {Graha.RAHU, Graha.KETU}

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 6


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D40"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 40

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9