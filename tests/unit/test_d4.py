"""D4 Chaturthamsha chart tests.

Test profile D4 placements (from Phase 3.12 golden snapshot):
- Sun: Scorpio 0.0785° (1st segment) -> Scorpio
- Moon: Aquarius 4.3848° (1st segment) -> Aquarius
- Mars: Sagittarius 28.8870° (4th segment) -> Virgo (10th from Sag)
- Mercury: Libra 28.1313° (4th segment) -> Cancer (10th from Libra)
- Jupiter: Aries 3.0677° (1st segment) -> Aries
- Venus: Virgo 14.4038° (2nd segment) -> Sagittarius (4th from Virgo)
- Saturn: Aries 19.0343° (3rd segment) -> Libra (7th from Aries)
- Rahu: Cancer 13.6118° (2nd segment) -> Libra (4th from Cancer)
- Ketu: Capricorn 13.6118° (2nd segment) -> Aries (4th from Capricorn)
- Ascendant: Cancer 24.8370° (4th segment) -> Aries (10th from Cancer)
"""

import pytest

from app.domain.charts.divisional.d4 import (
    D4_SEGMENT_WIDTH,
    build_d4_chart,
    longitude_to_d4_sign,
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
    return build_d4_chart(_ascendant(), POSITIONS)


class TestSegmentWidth:
    def test_segment_width(self) -> None:
        assert D4_SEGMENT_WIDTH == 7.5


class TestLongitudeToD4Sign:
    """Boundary tests for the D4 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        assert longitude_to_d4_sign(5.0) == 0

    def test_aries_second_segment_is_cancer(self) -> None:
        assert longitude_to_d4_sign(10.0) == 3

    def test_aries_third_segment_is_libra(self) -> None:
        assert longitude_to_d4_sign(20.0) == 6

    def test_aries_fourth_segment_is_capricorn(self) -> None:
        assert longitude_to_d4_sign(25.0) == 9

    def test_7_5_boundary_moves_to_second(self) -> None:
        assert longitude_to_d4_sign(7.5) == 3  # Cancer

    def test_7_499_still_first(self) -> None:
        assert longitude_to_d4_sign(7.499) == 0  # Aries

    def test_15_boundary_moves_to_third(self) -> None:
        assert longitude_to_d4_sign(15.0) == 6  # Libra

    def test_22_5_boundary_moves_to_fourth(self) -> None:
        assert longitude_to_d4_sign(22.5) == 9  # Capricorn


class TestTestProfileD4:
    def test_sun_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_moon_in_aquarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 10
        assert p.divisional_sign_name == "Aquarius"

    def test_mars_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_mercury_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_jupiter_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_venus_in_sagittarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 8
        assert p.divisional_sign_name == "Sagittarius"

    def test_saturn_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_rahu_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_ketu_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"


class TestAscendantD4:
    def test_ascendant_in_aries(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° is 4th segment -> Aries (10th from Cancer)."""
        assert chart.ascendant_sign_index == 0
        assert chart.ascendant_sign_name == "Aries"


class TestSignPlanets:
    def test_aries_has_jupiter_and_ketu(self, chart: DivisionalChart) -> None:
        aries = chart.sign_planets[0]
        assert set(aries) == {Graha.JUPITER, Graha.KETU}

    def test_libra_has_saturn_and_rahu(self, chart: DivisionalChart) -> None:
        libra = chart.sign_planets[6]
        assert set(libra) == {Graha.SATURN, Graha.RAHU}

    def test_six_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 7


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D4"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 4

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9