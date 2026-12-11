"""D9 Navamsa chart tests.

Test profile D9 placements (independently verified):
- Sun: Scorpio 0.0785° (fixed, seg 1) -> Cancer
- Moon: Aquarius 4.3848° (fixed, seg 2) -> Scorpio
- Mars: Sagittarius 28.8870° (dual, seg 9) -> Sagittarius
- Mercury: Libra 28.1313° (movable, seg 9) -> Gemini
- Jupiter: Aries 3.0677° (movable, seg 1) -> Aries
- Venus: Virgo 14.4038° (dual, seg 5) -> Taurus
- Saturn: Aries 19.0343° (movable, seg 6) -> Virgo
- Rahu: Cancer 13.6118° (movable, seg 5) -> Scorpio
- Ketu: Capricorn 13.6118° (movable, seg 5) -> Taurus
- Ascendant: Cancer 24.8370° (movable, seg 8) -> Aquarius
"""

import pytest

from app.domain.charts.divisional.d9 import (
    D9_DIVISION,
    D9_SEGMENT_WIDTH,
    MODALITY_OFFSET,
    _modality,
    build_d9_chart,
    longitude_to_d9_sign,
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
    return build_d9_chart(_ascendant(), POSITIONS)


class TestConstants:
    def test_division_is_nine(self) -> None:
        assert D9_DIVISION == 9

    def test_segment_width(self) -> None:
        assert D9_SEGMENT_WIDTH == pytest.approx(30.0 / 9.0, abs=1e-9)

    def test_modality_offsets(self) -> None:
        assert MODALITY_OFFSET[0] == 0   # movable
        assert MODALITY_OFFSET[1] == 8   # fixed
        assert MODALITY_OFFSET[2] == 4   # dual


class TestModality:
    """Verify the modality classification via index % 3."""

    def test_movable_signs(self) -> None:
        for sign_index in (0, 3, 6, 9):
            assert _modality(sign_index) == 0

    def test_fixed_signs(self) -> None:
        for sign_index in (1, 4, 7, 10):
            assert _modality(sign_index) == 1

    def test_dual_signs(self) -> None:
        for sign_index in (2, 5, 8, 11):
            assert _modality(sign_index) == 2


class TestLongitudeToD9Sign:
    """Boundary tests for the D9 mapping."""

    def test_aries_first_segment_is_aries(self) -> None:
        assert longitude_to_d9_sign(2.0) == 0

    def test_aries_ninth_segment_is_sagittarius(self) -> None:
        """Aries (movable) 9th segment -> (0 + 8) % 12 = 8 = Sagittarius."""
        assert longitude_to_d9_sign(28.0) == 8

    def test_taurus_first_segment_is_capricorn(self) -> None:
        """Taurus (fixed) 1st segment -> start from 9th from Taurus = Capricorn."""
        assert longitude_to_d9_sign(32.0) == 9

    def test_gemini_first_segment_is_libra(self) -> None:
        """Gemini (dual) 1st segment -> start from 5th from Gemini = Libra."""
        assert longitude_to_d9_sign(62.0) == 6

    def test_cancer_first_segment_is_cancer(self) -> None:
        """Cancer (movable) 1st segment -> Cancer."""
        assert longitude_to_d9_sign(92.0) == 3

    def test_scorpio_first_segment_is_cancer(self) -> None:
        """Scorpio (fixed) 1st segment -> 9th from Scorpio = Cancer."""
        assert longitude_to_d9_sign(212.0) == 3


class TestTestProfileD9:
    def test_sun_in_cancer(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SUN]
        assert p.divisional_sign_index == 3
        assert p.divisional_sign_name == "Cancer"

    def test_moon_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MOON]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_mars_in_sagittarius(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MARS]
        assert p.divisional_sign_index == 8
        assert p.divisional_sign_name == "Sagittarius"

    def test_mercury_in_gemini(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.MERCURY]
        assert p.divisional_sign_index == 2
        assert p.divisional_sign_name == "Gemini"

    def test_jupiter_in_aries(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.JUPITER]
        assert p.divisional_sign_index == 0
        assert p.divisional_sign_name == "Aries"

    def test_venus_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.VENUS]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"

    def test_saturn_in_virgo(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.SATURN]
        assert p.divisional_sign_index == 5
        assert p.divisional_sign_name == "Virgo"

    def test_rahu_in_scorpio(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.RAHU]
        assert p.divisional_sign_index == 7
        assert p.divisional_sign_name == "Scorpio"

    def test_ketu_in_taurus(self, chart: DivisionalChart) -> None:
        p = chart.placements[Graha.KETU]
        assert p.divisional_sign_index == 1
        assert p.divisional_sign_name == "Taurus"


class TestAscendantD9:
    def test_ascendant_in_aquarius(self, chart: DivisionalChart) -> None:
        """Cancer 24.837° (movable, seg 8) -> Aquarius."""
        assert chart.ascendant_sign_index == 10
        assert chart.ascendant_sign_name == "Aquarius"


class TestSignPlanets:
    def test_moon_rahu_conjunct_in_scorpio(self, chart: DivisionalChart) -> None:
        scorpio = chart.sign_planets[7]
        assert set(scorpio) == {Graha.MOON, Graha.RAHU}

    def test_venus_ketu_conjunct_in_taurus(self, chart: DivisionalChart) -> None:
        taurus = chart.sign_planets[1]
        assert set(taurus) == {Graha.VENUS, Graha.KETU}

    def test_seven_signs_occupied(self, chart: DivisionalChart) -> None:
        assert len(chart.sign_planets) == 7


class TestChartMetadata:
    def test_chart_type(self, chart: DivisionalChart) -> None:
        assert chart.chart_type == "D9"

    def test_division(self, chart: DivisionalChart) -> None:
        assert chart.division == 9

    def test_all_nine_grahas(self, chart: DivisionalChart) -> None:
        assert len(chart.placements) == 9