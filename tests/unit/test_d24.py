"""D24 Chaturvimshamsha chart tests.

Test profile D24 placements:
- Sun: Scorpio 0.0785° (even, seg 1) -> Cancer
- Moon: Aquarius 4.3848° (odd, seg 4) -> Scorpio
- Mars: Sagittarius 28.8870° (odd, seg 24) -> Cancer
- Mercury: Libra 28.1313° (odd, seg 23) -> Gemini
- Jupiter: Aries 3.0677° (odd, seg 3) -> Libra
- Venus: Virgo 14.4038° (even, seg 12) -> Gemini
- Saturn: Aries 19.0343° (odd, seg 16) -> Scorpio
- Rahu: Cancer 13.6118° (even, seg 11) -> Taurus
- Ketu: Capricorn 13.6118° (even, seg 11) -> Taurus
- Ascendant: Cancer 24.8370° (even, seg 20) -> Aquarius
"""

import pytest

from app.domain.charts.divisional.d24 import (
    D24_DIVISION,
    D24_SEGMENT_WIDTH,
    START_SIGNS,
    build_d24_chart,
    longitude_to_d24_sign,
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
    return build_d24_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_twenty_four(self) -> None:
        assert D24_DIVISION == 24

    def test_segment_width(self) -> None:
        assert D24_SEGMENT_WIDTH == 1.25

    def test_start_signs(self) -> None:
        assert START_SIGNS[0] == 4   # odd -> Leo
        assert START_SIGNS[1] == 3   # even -> Cancer


class TestLongitudeToD24Sign:
    """Boundary tests for the D24 mapping."""

    def test_aries_first_segment_is_leo(self) -> None:
        """Aries (odd) seg 1 -> Leo."""
        assert longitude_to_d24_sign(0.5) == 4

    def test_aries_last_segment_is_leo(self) -> None:
        """Aries (odd) seg 24 -> (4+23)%12=3=Cancer."""
        assert longitude_to_d24_sign(29.0) == 3

    def test_taurus_first_segment_is_cancer(self) -> None:
        """Taurus (even) seg 1 -> Cancer."""
        assert longitude_to_d24_sign(31.0) == 3

    def test_taurus_last_segment_is_cancer(self) -> None:
        """Taurus (even) seg 24 -> (3+23)%12=2=Gemini."""
        assert longitude_to_d24_sign(59.0) == 2


class TestTestProfileD24:
    def test_sun_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_moon_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_mars_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_mercury_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_jupiter_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_venus_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_saturn_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_rahu_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_ketu_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"


class TestAscendantD24:
    def test_ascendant_in_aquarius(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (even, seg 20) -> Aquarius."""
        assert chart.ascendant_sign_index == 10
        assert chart.ascendant_sign_name == "Aquarius"


class TestSignPlanets:
    def test_cancer_has_sun_mars(self, chart: DivisionalChart) -> None:
        cancer = chart.sign_planets[3]
        assert set(cancer) == {Graha.SUN, Graha.MARS}

    def test_scorpio_has_moon_saturn(self, chart: DivisionalChart) -> None:
        scorpio = chart.sign_planets[7]
        assert set(scorpio) == {Graha.MOON, Graha.SATURN}

    def test_gemini_has_mercury_venus(self, chart: DivisionalChart) -> None:
        gemini = chart.sign_planets[2]
        assert set(gemini) == {Graha.MERCURY, Graha.VENUS}

    def test_taurus_has_rahu_ketu(self, chart: DivisionalChart) -> None:
        taurus = chart.sign_planets[1]
        assert set(taurus) == {Graha.RAHU, Graha.KETU}

    def test_six_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 5


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D24"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 24

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9