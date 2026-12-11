"""D12 Dwadashamsha chart tests.

Test profile D12 placements (computed with uniform rule):
- Sun: Scorpio 0.0785° (seg 1) -> Scorpio
- Moon: Aquarius 4.3848° (seg 2) -> Pisces
- Mars: Sagittarius 28.8870° (seg 12) -> Scorpio
- Mercury: Libra 28.1313° (seg 12) -> Virgo
- Jupiter: Aries 3.0677° (seg 2) -> Taurus
- Venus: Virgo 14.4038° (seg 6) -> Aquarius
- Saturn: Aries 19.0343° (seg 8) -> Scorpio
- Rahu: Cancer 13.6118° (seg 6) -> Sagittarius
- Ketu: Capricorn 13.6118° (seg 6) -> Gemini
- Ascendant: Cancer 24.8370° (seg 10) -> Aries
"""

import pytest

from app.domain.charts.divisional.d12 import (
    D12_DIVISION,
    D12_SEGMENT_WIDTH,
    build_d12_chart,
    longitude_to_d12_sign,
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
    return build_d12_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_twelve(self) -> None:
        assert D12_DIVISION == 12

    def test_segment_width(self) -> None:
        assert D12_SEGMENT_WIDTH == 2.5


class TestLongitudeToD12Sign:
    """Boundary tests for the D12 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        assert longitude_to_d12_sign(1.0) == 0

    def test_aries_second_segment_is_taurus(self) -> None:
        assert longitude_to_d12_sign(3.0) == 1

    def test_aries_twelfth_segment_is_pisces(self) -> None:
        assert longitude_to_d12_sign(28.0) == 11

    def test_taurus_first_segment_is_taurus(self) -> None:
        assert longitude_to_d12_sign(31.0) == 1

    def test_cancer_twelfth_segment_is_gemini(self) -> None:
        """Cancer (3) 12th segment -> (3+11)%12=2=Gemini."""
        assert longitude_to_d12_sign(118.0) == 2

    def test_2_5_boundary_moves_to_second(self) -> None:
        assert longitude_to_d12_sign(2.5) == 1

    def test_2_499_still_first(self) -> None:
        assert longitude_to_d12_sign(2.499) == 0

    def test_27_5_boundary_moves_to_twelfth(self) -> None:
        assert longitude_to_d12_sign(27.5) == 11


class TestTestProfileD12:
    def test_sun_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_moon_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_mars_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_mercury_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_jupiter_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_venus_in_aquarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 10
        assert p.divisional_sign_name == "Aquarius"

    def test_saturn_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_rahu_in_sagittarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 8
        assert p.divisional_sign_name == "Sagittarius"

    def test_ketu_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"


class TestAscendantD12:
    def test_ascendant_in_aries(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (seg 10) -> Aries."""
        assert chart.ascendant_sign_index == 0
        assert chart.ascendant_sign_name == "Aries"


class TestSignPlanets:
    def test_scorpio_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Sun, Mars, Saturn in Scorpio."""
        scorpio = chart.sign_planets[7]
        assert set(scorpio) == {Graha.SUN, Graha.MARS, Graha.SATURN}
        assert len(scorpio) == 3

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 7


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D12"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 12

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9