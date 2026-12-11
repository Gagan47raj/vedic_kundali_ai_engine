"""D7 Saptamsha chart tests.

Test profile D7 placements (from Phase 3.12 golden snapshot):
- Sun: Scorpio 0.0785° (odd, seg 1) -> Scorpio
- Moon: Aquarius 4.3848° (odd, seg 2) -> Pisces (Aquarius + 1)
- Mars: Sagittarius 28.8870° (odd, seg 7) -> Gemini (Sagittarius + 6)
- Mercury: Libra 28.1313° (odd, seg 7) -> Aries (Libra + 6)
- Jupiter: Aries 3.0677° (odd, seg 1) -> Aries
- Venus: Virgo 14.4038° (even, seg 4) -> Gemini (Virgo + 6 + 3)
- Saturn: Aries 19.0343° (odd, seg 5) -> Leo (Aries + 4)
- Rahu: Cancer 13.6118° (even, seg 4) -> Aries (Cancer + 6 + 3)
- Ketu: Capricorn 13.6118° (even, seg 4) -> Libra (Capricorn + 6 + 3)
- Ascendant: Cancer 24.8370° (even, seg 6) -> Gemini (Cancer + 6 + 5)
"""

import pytest

from app.domain.charts.divisional.d7 import (
    D7_DIVISION,
    build_d7_chart,
    longitude_to_d7_sign,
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
    return build_d7_chart(_ascendant(), POSITIONS)


class TestDivision:
    def test_division_is_seven(self) -> None:
        assert D7_DIVISION == 7


class TestLongitudeToD7Sign:
    """Boundary tests for the D7 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (odd) 2° -> segment 1 -> Aries."""
        assert longitude_to_d7_sign(2.0) == 0

    def test_aries_second_segment_is_taurus(self) -> None:
        """Aries (odd) 5° -> segment 2 -> Taurus."""
        assert longitude_to_d7_sign(5.0) == 1

    def test_aries_seventh_segment_is_libra(self) -> None:
        """Aries (odd) 28° -> segment 7 -> Libra."""
        assert longitude_to_d7_sign(28.0) == 6

    def test_taurus_first_segment_is_scorpio(self) -> None:
        """Taurus (even) 2° -> segment 1 -> 7th from Taurus = Scorpio."""
        assert longitude_to_d7_sign(32.0) == 7

    def test_taurus_second_segment_is_sagittarius(self) -> None:
        """Taurus (even) 5° -> segment 2 -> 8th from Taurus = Sagittarius."""
        assert longitude_to_d7_sign(35.0) == 8

    def test_cancer_first_segment_is_capricorn(self) -> None:
        """Cancer (even) 2° -> segment 1 -> 7th from Cancer = Capricorn."""
        assert longitude_to_d7_sign(92.0) == 9


class TestTestProfileD7:
    def test_sun_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_moon_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_mars_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_mercury_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_jupiter_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_venus_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_saturn_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_rahu_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_ketu_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"


class TestAscendantD7:
    def test_ascendant_in_gemini(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 6) -> Gemini (Cancer + 6 + 5)."""
        assert chart.ascendant_sign_index == 2
        assert chart.ascendant_sign_name == "Gemini"


class TestSignPlanets:
    def test_aries_has_triple_conjunction(self, chart: DivisionalChart) -> None:
        """Jupiter, Mercury, Rahu in Aries."""
        aries = chart.sign_planets[0]
        assert set(aries) == {Graha.JUPITER, Graha.MERCURY, Graha.RAHU}
        assert len(aries) == 3

    def test_gemini_has_mars_venus(self, chart: DivisionalChart) -> None:
        """Mars and Venus in Gemini."""
        gemini = chart.sign_planets[2]
        assert set(gemini) == {Graha.MARS, Graha.VENUS}

    def test_six_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 6


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D7"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 7

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9