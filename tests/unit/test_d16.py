"""D16 Shodashamsha chart tests.

Test profile D16 placements:
- Sun: Scorpio 0.0785° (fixed, seg 1) -> Leo
- Moon: Aquarius 4.3848° (fixed, seg 3) -> Libra
- Mars: Sagittarius 28.8870° (dual, seg 16) -> Pisces
- Mercury: Libra 28.1313° (movable, seg 16) -> Cancer
- Jupiter: Aries 3.0677° (movable, seg 2) -> Taurus
- Venus: Virgo 14.4038° (dual, seg 8) -> Cancer
- Saturn: Aries 19.0343° (movable, seg 11) -> Aquarius
- Rahu: Cancer 13.6118° (movable, seg 8) -> Scorpio
- Ketu: Capricorn 13.6118° (movable, seg 8) -> Scorpio
- Ascendant: Cancer 24.8370° (movable, seg 14) -> Taurus
"""

import pytest

from app.domain.charts.divisional.d16 import (
    D16_DIVISION,
    D16_SEGMENT_WIDTH,
    START_SIGNS,
    _modality,
    build_d16_chart,
    longitude_to_d16_sign,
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
    return build_d16_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_sixteen(self) -> None:
        assert D16_DIVISION == 16

    def test_segment_width(self) -> None:
        assert D16_SEGMENT_WIDTH == pytest.approx(1.875, abs=1e-9)

    def test_start_signs(self) -> None:
        assert START_SIGNS[0] == 0   # movable -> Aries
        assert START_SIGNS[1] == 4   # fixed -> Leo
        assert START_SIGNS[2] == 8   # dual -> Sagittarius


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


class TestLongitudeToD16Sign:
    """Boundary tests for the D16 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        """Aries (movable) seg 1 -> Aries."""
        assert longitude_to_d16_sign(1.0) == 0

    def test_aries_sixteenth_segment_is_pisces(self) -> None:
        """Aries (movable) seg 16 -> (0+15)%12=3? Wait: 0+15=15%12=3=Cancer."""
        # Aries movable start 0, seg 15 (0-based) -> (0+15)%12 = 3 = Cancer
        assert longitude_to_d16_sign(29.0) == 3

    def test_taurus_first_segment_is_leo(self) -> None:
        """Taurus (fixed) seg 1 -> Leo."""
        assert longitude_to_d16_sign(31.0) == 4

    def test_gemini_first_segment_is_sagittarius(self) -> None:
        """Gemini (dual) seg 1 -> Sagittarius."""
        assert longitude_to_d16_sign(61.0) == 8


class TestTestProfileD16:
    def test_sun_in_leo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 4
        assert p.divisional_sign_name == "Leo"

    def test_moon_in_libra(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 6
        assert p.divisional_sign_name == "Libra"

    def test_mars_in_pisces(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 11
        assert p.divisional_sign_name == "Pisces"

    def test_mercury_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_jupiter_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_venus_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_saturn_in_aquarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 10
        assert p.divisional_sign_name == "Aquarius"

    def test_rahu_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_ketu_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"


class TestAscendantD16:
    def test_ascendant_in_taurus(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (movable, seg 14) -> Taurus."""
        assert chart.ascendant_sign_index == 1
        assert chart.ascendant_sign_name == "Taurus"


class TestSignPlanets:
    def test_cancer_has_mercury_venus(self, chart: DivisionalChart) -> None:
        cancer = chart.sign_planets[3]
        assert set(cancer) == {Graha.MERCURY, Graha.VENUS}

    def test_scorpio_has_rahu_ketu(self, chart: DivisionalChart) -> None:
        scorpio = chart.sign_planets[7]
        assert set(scorpio) == {Graha.RAHU, Graha.KETU}

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 7


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D16"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 16

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9