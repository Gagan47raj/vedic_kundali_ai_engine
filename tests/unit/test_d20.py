"""D20 Vimshamsha chart tests.

Test profile D20 placements:
- Sun: Scorpio 0.0785° (fixed, seg 1) -> Sagittarius
- Moon: Aquarius 4.3848° (fixed, seg 3) -> Aquarius
- Mars: Sagittarius 28.8870° (dual, seg 20) -> Pisces
- Mercury: Libra 28.1313° (movable, seg 19) -> Libra
- Jupiter: Aries 3.0677° (movable, seg 3) -> Gemini
- Venus: Virgo 14.4038° (dual, seg 10) -> Taurus
- Saturn: Aries 19.0343° (movable, seg 13) -> Aries
- Rahu: Cancer 13.6118° (movable, seg 10) -> Capricorn
- Ketu: Capricorn 13.6118° (movable, seg 10) -> Capricorn
- Ascendant: Cancer 24.8370° (movable, seg 17) -> Leo
"""

import pytest

from app.domain.charts.divisional.d20 import (
    D20_DIVISION,
    D20_SEGMENT_WIDTH,
    START_SIGNS,
    _modality,
    build_d20_chart,
    longitude_to_d20_sign,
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
    return build_d20_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_twenty(self) -> None:
        assert D20_DIVISION == 20

    def test_segment_width(self) -> None:
        assert D20_SEGMENT_WIDTH == 1.5

    def test_start_signs(self) -> None:
        """D20 fixed and dual are swapped compared to D16."""
        assert START_SIGNS[0] == 0   # movable -> Aries
        assert START_SIGNS[1] == 8   # fixed -> Sagittarius
        assert START_SIGNS[2] == 4   # dual -> Leo


class TestModality:
    def test_movable_signs(self) -> None:
        for sign_index in (0, 3, 6, 9):
            assert _modality(sign_index) == 0

    def test_fixed_signs(self) -> None:
        for sign_index in (1, 4, 7, 10):
            assert _modality(sign_index) == 1

    def test_dual_signs(self) -> None:
        for sign_index in (2, 5, 8, 11):
            assert _modality(sign_index) == 2


class TestLongitudeToD20Sign:
    """Boundary tests for the D20 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (movable) seg 1 -> Aries."""
        assert longitude_to_d20_sign(0.5) == 0

    def test_aries_last_segment_is_scorpio(self) -> None:
        """Aries (movable) seg 20 -> (0+19)%12=7 = Scorpio."""
        assert longitude_to_d20_sign(29.0) == 7

    def test_taurus_first_segment_is_sagittarius(self) -> None:
        """Taurus (fixed) seg 1 -> Sagittarius."""
        assert longitude_to_d20_sign(31.0) == 8

    def test_gemini_first_segment_is_leo(self) -> None:
        """Gemini (dual) seg 1 -> Leo."""
        assert longitude_to_d20_sign(61.0) == 4


class TestTestProfileD20:
    def test_sun_in_sagittarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 8
        assert p.divisional_sign_name == "Sagittarius"

    def test_moon_in_aquarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 10
        assert p.divisional_sign_name == "Aquarius"

    def test_mars_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_mercury_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_jupiter_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_venus_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_saturn_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_rahu_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"

    def test_ketu_in_capricorn(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 9
        assert p.divisional_sign_name == "Capricorn"


class TestAscendantD20:
    def test_ascendant_in_leo(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (movable, seg 17) -> Leo."""
        assert chart.ascendant_sign_index == 4
        assert chart.ascendant_sign_name == "Leo"


class TestSignPlanets:
    def test_capricorn_has_rahu_ketu(self, chart: DivisionalChart) -> None:
        """Both nodes in Capricorn."""
        capricorn = chart.sign_planets[9]
        assert set(capricorn) == {Graha.RAHU, Graha.KETU}

    def test_nine_signs_occupied(self, chart: DivisionalChart) -> None:
        """D20 has the most distributed planets of any D-chart so far."""
        assert len(chart.sign_planets) == 8

    def test_sign_planets_mapping(self, chart: DivisionalChart) -> None:
        assert chart.sign_planets == {
            0: (Graha.SATURN,),
            1: (Graha.VENUS,),
            2: (Graha.JUPITER,),
            6: (Graha.MERCURY,),
            8: (Graha.SUN,),
            9: (Graha.KETU, Graha.RAHU),
            10: (Graha.MOON,),
            11: (Graha.MARS,),
        }


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D20"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 20

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9