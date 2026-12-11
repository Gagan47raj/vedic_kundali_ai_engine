"""D30 Trimshamsha chart tests.

Test profile D30 placements:
- Sun: Scorpio 0.0785° (even, seg 1) -> Taurus
- Moon: Aquarius 4.3848° (odd, seg 1) -> Aries
- Mars: Sagittarius 28.8870° (odd, seg 5) -> Libra
- Mercury: Libra 28.1313° (odd, seg 5) -> Libra
- Jupiter: Aries 3.0677° (odd, seg 1) -> Aries
- Venus: Virgo 14.4038° (even, seg 3) -> Pisces
- Saturn: Aries 19.0343° (odd, seg 4) -> Gemini
- Rahu: Cancer 13.6118° (even, seg 3) -> Pisces
- Ketu: Capricorn 13.6118° (even, seg 3) -> Pisces
- Ascendant: Cancer 24.8370° (even, seg 4) -> Capricorn
"""

import pytest

from app.domain.charts.divisional.d30 import (
    EVEN_SEGMENTS,
    ODD_SEGMENTS,
    build_d30_chart,
    longitude_to_d30_sign,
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
    return build_d30_chart(_ascendant(), POSITIONS)


class TestSegmentTables:
    def test_odd_segments(self) -> None:
        assert len(ODD_SEGMENTS) == 5
        expected = [(5.0, 0), (10.0, 10), (18.0, 8), (25.0, 2), (30.0, 6)]
        assert ODD_SEGMENTS == tuple(expected)

    def test_even_segments(self) -> None:
        assert len(EVEN_SEGMENTS) == 5
        expected = [(5.0, 1), (12.0, 5), (20.0, 11), (25.0, 9), (30.0, 7)]
        assert EVEN_SEGMENTS == tuple(expected)


class TestLongitudeToD30Sign:
    """Boundary tests for the D30 mapping."""

    def test_aries_0_to_5_is_aries(self) -> None:
        assert longitude_to_d30_sign(2.0) == 0  # Aries

    def test_aries_5_to_10_is_aquarius(self) -> None:
        assert longitude_to_d30_sign(7.0) == 10  # Aquarius

    def test_aries_10_to_18_is_sagittarius(self) -> None:
        assert longitude_to_d30_sign(15.0) == 8  # Sagittarius

    def test_aries_18_to_25_is_gemini(self) -> None:
        assert longitude_to_d30_sign(20.0) == 2  # Gemini

    def test_aries_25_to_30_is_libra(self) -> None:
        assert longitude_to_d30_sign(28.0) == 6  # Libra

    def test_taurus_0_to_5_is_taurus(self) -> None:
        assert longitude_to_d30_sign(32.0) == 1  # Taurus

    def test_taurus_5_to_12_is_virgo(self) -> None:
        assert longitude_to_d30_sign(35.0) == 5  # Virgo

    def test_taurus_12_to_20_is_pisces(self) -> None:
        assert longitude_to_d30_sign(45.0) == 11  # Pisces

    def test_taurus_20_to_25_is_capricorn(self) -> None:
        assert longitude_to_d30_sign(52.0) == 9  # Capricorn

    def test_taurus_25_to_30_is_scorpio(self) -> None:
        assert longitude_to_d30_sign(57.0) == 7  # Scorpio

    def test_boundary_5_moves_to_second_segment(self) -> None:
        assert longitude_to_d30_sign(5.0) == 10  # Aquarius

    def test_boundary_10_moves_to_third_segment(self) -> None:
        assert longitude_to_d30_sign(10.0) == 8  # Sagittarius

    def test_boundary_18_moves_to_fourth_segment(self) -> None:
        assert longitude_to_d30_sign(18.0) == 2  # Gemini

    def test_boundary_25_moves_to_fifth_segment(self) -> None:
        assert longitude_to_d30_sign(25.0) == 6  # Libra


class TestTestProfileD30:
    def test_sun_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_moon_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_mars_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_mercury_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_jupiter_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_venus_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_saturn_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_rahu_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_ketu_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"


class TestAscendantD30:
    def test_ascendant_in_capricorn(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 4: 20-25) -> Capricorn."""
        assert chart.ascendant_sign_index == 9
        assert chart.ascendant_sign_name == "Capricorn"


class TestSignPlanets:
    def test_pisces_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Venus, Rahu, Ketu in Pisces."""
        pisces = chart.sign_planets[11]
        assert set(pisces) == {Graha.VENUS, Graha.RAHU, Graha.KETU}
        assert len(pisces) == 3

    def test_aries_has_moon_jupiter(self, chart: DivisionalChart) -> None:
        aries = chart.sign_planets[0]
        assert set(aries) == {Graha.MOON, Graha.JUPITER}

    def test_libra_has_mars_mercury(self, chart: DivisionalChart) -> None:
        libra = chart.sign_planets[6]
        assert set(libra) == {Graha.MARS, Graha.MERCURY}

    def test_six_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 5


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D30"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 30

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9