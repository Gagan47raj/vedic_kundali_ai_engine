"""D2 Hora chart tests.

Test profile D2 placements (from Phase 3.12 golden snapshot):
- Sun: Scorpio 0.0785° (even sign, first half) -> Cancer
- Moon: Aquarius 4.3848° (odd sign, first half) -> Leo
- Mars: Sagittarius 28.8870° (odd sign, second half) -> Cancer
- Mercury: Libra 28.1313° (odd sign, second half) -> Cancer
- Jupiter: Aries 3.0677° (odd sign, first half) -> Leo
- Venus: Virgo 14.4038° (even sign, first half) -> Cancer
- Saturn: Aries 19.0343° (odd sign, second half) -> Cancer
- Rahu: Cancer 13.6118° (even sign, first half) -> Cancer
- Ketu: Capricorn 13.6118° (even sign, first half) -> Cancer
- Ascendant: Cancer 24.8370° (even sign, second half) -> Leo
"""

import pytest

from app.domain.charts.divisional.d2 import (
    MOON_HORA_SIGN,
    SUN_HORA_SIGN,
    build_d2_chart,
    longitude_to_d2_sign,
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
    return build_d2_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_moon_hora_sign_is_cancer(self) -> None:
        assert MOON_HORA_SIGN == 3

    def test_sun_hora_sign_is_leo(self) -> None:
        assert SUN_HORA_SIGN == 4


class TestLongitudeToD2Sign:
    """Boundary tests for the D2 mapping."""

    def test_aries_first_half_is_leo(self) -> None:
        """Aries (odd) 5° -> Leo."""
        assert longitude_to_d2_sign(5.0) == SUN_HORA_SIGN

    def test_aries_second_half_is_cancer(self) -> None:
        """Aries (odd) 20° -> Cancer."""
        assert longitude_to_d2_sign(20.0) == MOON_HORA_SIGN

    def test_taurus_first_half_is_cancer(self) -> None:
        """Taurus (even) 5° -> Cancer."""
        assert longitude_to_d2_sign(35.0) == MOON_HORA_SIGN

    def test_taurus_second_half_is_leo(self) -> None:
        """Taurus (even) 20° -> Leo."""
        assert longitude_to_d2_sign(50.0) == SUN_HORA_SIGN

    def test_15_boundary_moves_to_second_half(self) -> None:
        """Exactly 15° in Aries is second half -> Cancer."""
        assert longitude_to_d2_sign(15.0) == MOON_HORA_SIGN

    def test_14_999_still_first_half(self) -> None:
        assert longitude_to_d2_sign(14.999) == SUN_HORA_SIGN


class TestTestProfileD2:
    """Pinned to the test profile's D2 placements."""

    def test_sun_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_moon_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_mars_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.MARS].divisional_sign_index == 3

    def test_mercury_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.MERCURY].divisional_sign_index == 3

    def test_jupiter_in_leo(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.JUPITER].divisional_sign_index == 4

    def test_venus_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.VENUS].divisional_sign_index == 3

    def test_saturn_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.SATURN].divisional_sign_index == 3

    def test_rahu_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.RAHU].divisional_sign_index == 3

    def test_ketu_in_cancer(self, chart: DivisionalChart) -> None:
        assert chart.placements[Graha.KETU].divisional_sign_index == 3


class TestAscendantD2:
    def test_ascendant_in_leo(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° is even sign, second half -> Leo."""
        assert chart.ascendant_sign_index == 4
        assert chart.ascendant_sign_name == "Leo"


class TestSignPlanets:
    def test_cancer_has_seven_planets(self, chart: DivisionalChart) -> None:
        cancer_planets = chart.sign_planets[3]
        assert len(cancer_planets) == 7
        expected = {Graha.SUN, Graha.MARS, Graha.MERCURY,
                    Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU}
        assert set(cancer_planets) == expected

    def test_leo_has_two_planets(self, chart: DivisionalChart) -> None:
        leo_planets = chart.sign_planets[4]
        assert len(leo_planets) == 2
        assert set(leo_planets) == {Graha.MOON, Graha.JUPITER}

    def test_no_other_signs(self, chart: DivisionalChart) -> None:
        """Only Cancer and Leo exist in a D2 chart."""
        assert set(chart.sign_planets.keys()) <= {MOON_HORA_SIGN, SUN_HORA_SIGN}


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D2"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 2

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9
        for graha in Graha:
            assert graha in chart.placements