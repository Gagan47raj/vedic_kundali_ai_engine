"""D27 Saptavimshamsha (Bhamsha) chart tests.

Test profile D27 placements:
- Sun: Scorpio 0.0785° (water, seg 1) -> Capricorn
- Moon: Aquarius 4.3848° (air, seg 4) -> Capricorn
- Mars: Sagittarius 28.8870° (fire, seg 26) -> Taurus
- Mercury: Libra 28.1313° (air, seg 26) -> Scorpio
- Jupiter: Aries 3.0677° (fire, seg 3) -> Gemini
- Venus: Virgo 14.4038° (earth, seg 13) -> Cancer
- Saturn: Aries 19.0343° (fire, seg 18) -> Virgo
- Rahu: Cancer 13.6118° (water, seg 13) -> Capricorn
- Ketu: Capricorn 13.6118° (earth, seg 13) -> Cancer
- Ascendant: Cancer 24.8370° (water, seg 23) -> Scorpio
"""

import pytest

from app.domain.charts.divisional.d27 import (
    D27_DIVISION,
    D27_SEGMENT_WIDTH,
    START_SIGNS,
    _element,
    build_d27_chart,
    longitude_to_d27_sign,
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
    return build_d27_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_twenty_seven(self) -> None:
        assert D27_DIVISION == 27

    def test_segment_width(self) -> None:
        assert D27_SEGMENT_WIDTH == pytest.approx(30.0 / 27.0, abs=1e-9)

    def test_start_signs(self) -> None:
        assert START_SIGNS[0] == 0   # fire -> Aries
        assert START_SIGNS[1] == 3   # earth -> Cancer
        assert START_SIGNS[2] == 6   # air -> Libra
        assert START_SIGNS[3] == 9   # water -> Capricorn


class TestElement:
    def test_fire_signs(self) -> None:
        for sign_index in (0, 4, 8):
            assert _element(sign_index) == 0

    def test_earth_signs(self) -> None:
        for sign_index in (1, 5, 9):
            assert _element(sign_index) == 1

    def test_air_signs(self) -> None:
        for sign_index in (2, 6, 10):
            assert _element(sign_index) == 2

    def test_water_signs(self) -> None:
        for sign_index in (3, 7, 11):
            assert _element(sign_index) == 3


class TestLongitudeToD27Sign:
    """Boundary tests for the D27 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (fire) seg 1 -> Aries."""
        assert longitude_to_d27_sign(0.5) == 0

    def test_aries_last_segment_is_capricorn(self) -> None:
        """Aries (fire) seg 27 -> (0+26)%12=2=Gemini."""
        assert longitude_to_d27_sign(29.0) == 2

    def test_taurus_first_segment_is_cancer(self) -> None:
        """Taurus (earth) seg 1 -> Cancer."""
        assert longitude_to_d27_sign(31.0) == 3

    def test_gemini_first_segment_is_libra(self) -> None:
        """Gemini (air) seg 1 -> Libra."""
        assert longitude_to_d27_sign(61.0) == 6

    def test_cancer_first_segment_is_capricorn(self) -> None:
        """Cancer (water) seg 1 -> Capricorn."""
        assert longitude_to_d27_sign(91.0) == 9


class TestTestProfileD27:
    def test_sun_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"

    def test_moon_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"

    def test_mars_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_mercury_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_jupiter_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_venus_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_saturn_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_rahu_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"

    def test_ketu_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"


class TestAscendantD27:
    def test_ascendant_in_scorpio(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (water, seg 23) -> Scorpio."""
        assert chart.ascendant_sign_index == 7
        assert chart.ascendant_sign_name == "Scorpio"


class TestSignPlanets:
    def test_capricorn_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Sun, Moon, Rahu in Capricorn."""
        capricorn = chart.sign_planets[9]
        assert set(capricorn) == {Graha.SUN, Graha.MOON, Graha.RAHU}
        assert len(capricorn) == 3

    def test_cancer_has_venus_ketu(self, chart: DivisionalChart) -> None:
        cancer = chart.sign_planets[3]
        assert set(cancer) == {Graha.VENUS, Graha.KETU}

    def test_six_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 6


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D27"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 27

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9