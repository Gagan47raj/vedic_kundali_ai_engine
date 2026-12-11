"""D10 Dashamsa chart tests.

Test profile D10 placements (computed with the Parashari rule):
- Sun: Scorpio 0.0785° (even, seg 1) -> Cancer
- Moon: Aquarius 4.3848° (odd, seg 2) -> Pisces
- Mars: Sagittarius 28.8870° (odd, seg 10) -> Virgo
- Mercury: Libra 28.1313° (odd, seg 10) -> Cancer
- Jupiter: Aries 3.0677° (odd, seg 2) -> Taurus
- Venus: Virgo 14.4038° (even, seg 5) -> Virgo
- Saturn: Aries 19.0343° (odd, seg 7) -> Libra
- Rahu: Cancer 13.6118° (even, seg 5) -> Cancer
- Ketu: Capricorn 13.6118° (even, seg 5) -> Capricorn
- Ascendant: Cancer 24.8370° (even, seg 9) -> Scorpio
"""

import pytest

from app.domain.charts.divisional.d10 import (
    D10_DIVISION,
    D10_SEGMENT_WIDTH,
    build_d10_chart,
    longitude_to_d10_sign,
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
    return build_d10_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_ten(self) -> None:
        assert D10_DIVISION == 10

    def test_segment_width(self) -> None:
        assert D10_SEGMENT_WIDTH == 3.0


class TestLongitudeToD10Sign:
    """Boundary tests for the D10 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        assert longitude_to_d10_sign(2.0) == 0

    def test_aries_second_segment_is_taurus(self) -> None:
        assert longitude_to_d10_sign(5.0) == 1

    def test_aries_tenth_segment_is_capricorn(self) -> None:
        assert longitude_to_d10_sign(28.0) == 9

    def test_taurus_first_segment_is_capricorn(self) -> None:
        """Taurus (even) 1st segment -> 9th from Taurus = Capricorn."""
        assert longitude_to_d10_sign(32.0) == 9

    def test_taurus_second_segment_is_aquarius(self) -> None:
        """Taurus (even) 2nd segment -> 10th from Taurus = Aquarius."""
        assert longitude_to_d10_sign(35.0) == 10

    def test_cancer_first_segment_is_pisces(self) -> None:
        """Cancer (even) 1st segment -> 9th from Cancer = Pisces."""
        assert longitude_to_d10_sign(92.0) == 11


class TestTestProfileD10:
    def test_sun_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_moon_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_mars_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_mercury_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_jupiter_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_venus_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_saturn_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_rahu_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_ketu_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"


class TestAscendantD10:
    def test_ascendant_in_scorpio(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 9) -> Scorpio."""
        assert chart.ascendant_sign_index == 7
        assert chart.ascendant_sign_name == "Scorpio"


class TestSignPlanets:
    def test_cancer_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Sun, Mercury, Rahu in Cancer."""
        cancer = chart.sign_planets[3]
        assert set(cancer) == {Graha.SUN, Graha.MERCURY, Graha.RAHU}
        assert len(cancer) == 3

    def test_virgo_conjunction(self, chart: DivisionalChart) -> None:
        """Mars and Venus in Virgo."""
        virgo = chart.sign_planets[5]
        assert set(virgo) == {Graha.MARS, Graha.VENUS}

    def test_sign_planets_mapping(self, chart: DivisionalChart) -> None:
        assert chart.sign_planets == {
            1: (Graha.JUPITER,),
            3: (Graha.SUN, Graha.MERCURY, Graha.RAHU),
            5: (Graha.VENUS, Graha.MARS),
            6: (Graha.SATURN,),
            9: (Graha.KETU,),
            11: (Graha.MOON,),
        }

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 6


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D10"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 10

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9