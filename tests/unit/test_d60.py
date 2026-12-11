"""D60 Shashtiamsha chart tests.

Test profile D60 placements:
- Sun: Scorpio 0.0785° (even, seg 1) -> Taurus
- Moon: Aquarius 4.3848° (odd, seg 9) -> Libra
- Mars: Sagittarius 28.8870° (odd, seg 58) -> Virgo
- Mercury: Libra 28.1313° (odd, seg 57) -> Gemini
- Jupiter: Aries 3.0677° (odd, seg 7) -> Libra
- Venus: Virgo 14.4038° (even, seg 29) -> Cancer
- Saturn: Aries 19.0343° (odd, seg 39) -> Gemini
- Rahu: Cancer 13.6118° (even, seg 28) -> Aries
- Ketu: Capricorn 13.6118° (even, seg 28) -> Libra
- Ascendant: Cancer 24.8370° (even, seg 50) -> Aquarius
"""

import pytest

from app.domain.charts.divisional.d60 import (
    D60_DIVISION,
    D60_SEGMENT_WIDTH,
    build_d60_chart,
    longitude_to_d60_sign,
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
    return build_d60_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_sixty(self) -> None:
        assert D60_DIVISION == 60

    def test_segment_width(self) -> None:
        assert D60_SEGMENT_WIDTH == 0.5


class TestLongitudeToD60Sign:
    """Boundary tests for the D60 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (odd) seg 1 -> Aries."""
        assert longitude_to_d60_sign(0.25) == 0

    def test_aries_last_segment_is_pisces(self) -> None:
        """Aries (odd) seg 60 -> (0+59)%12=11=Pisces."""
        assert longitude_to_d60_sign(29.75) == 11

    def test_taurus_first_segment_is_scorpio(self) -> None:
        """Taurus (even) seg 1 -> 7th from Taurus = Scorpio."""
        assert longitude_to_d60_sign(30.25) == 7

    def test_taurus_last_segment_is_libra(self) -> None:
        """Taurus (even) seg 60 -> (1+6+59)%12=66%12=6=Libra."""
        assert longitude_to_d60_sign(59.75) == 6

    def test_boundary_0_5_moves_to_second_segment(self) -> None:
        assert longitude_to_d60_sign(0.5) == 1


class TestTestProfileD60:
    def test_sun_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_moon_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_mars_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_mercury_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_jupiter_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_venus_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_saturn_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_rahu_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_ketu_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"


class TestAscendantD60:
    def test_ascendant_in_aquarius(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 50) -> Aquarius."""
        assert chart.ascendant_sign_index == 10
        assert chart.ascendant_sign_name == "Aquarius"


class TestSignPlanets:
    def test_libra_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Moon, Jupiter, Ketu in Libra."""
        libra = chart.sign_planets[6]
        assert set(libra) == {Graha.MOON, Graha.JUPITER, Graha.KETU}
        assert len(libra) == 3

    def test_gemini_has_mercury_saturn(self, chart: DivisionalChart) -> None:
        gemini = chart.sign_planets[2]
        assert set(gemini) == {Graha.MERCURY, Graha.SATURN}

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 6


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D60"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 60

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9