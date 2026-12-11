"""Planetary dignity tests.

Test profile dignity states (from Phase 3.12 golden snapshot):

- Sun: Scorpio 0.0785° -> neutral (not exalted/debilitated/own/Mool Trikona)
- Moon: Aquarius 4.3848° -> neutral
- Mars: Sagittarius 28.8870° -> neutral
- Mercury: Libra 28.1313° -> neutral
- Jupiter: Aries 3.0677° -> neutral
- Venus: Virgo 14.4038° -> debilitated (Venus debilitated in Virgo)
- Saturn: Aries 19.0343° -> debilitated (Saturn debilitated in Aries)
- Rahu: Cancer 13.6118° -> neutral
- Ketu: Capricorn 13.6118° -> neutral
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.dignity import (
    DEBILITATION,
    EXALTATION,
    MOOL_TRIKONA,
    OWN_SIGNS,
    classify_dignity,
)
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
RETROGRADES = {
    Graha.SUN: False, Graha.MOON: False, Graha.MARS: False,
    Graha.MERCURY: True, Graha.JUPITER: True, Graha.VENUS: False,
    Graha.SATURN: True, Graha.RAHU: True, Graha.KETU: True,
}


def _ascendant() -> AscendantResult:
    sign = longitude_to_sign(ASC_LONGITUDE)
    return AscendantResult(ASC_LONGITUDE, sign.sign_index, sign.degree_in_sign, 21.191046)


@pytest.fixture
def chart() -> D1Chart:
    return build_d1_chart(_ascendant(), POSITIONS, RETROGRADES)


class TestDignityTables:
    def test_exaltation_and_debilitation_are_opposite(self) -> None:
        for graha in EXALTATION:
            exalt_sign, _ = EXALTATION[graha]
            debil_sign, _ = DEBILITATION[graha]
            assert (exalt_sign + 6) % 12 == debil_sign

    def test_each_graha_has_exaltation(self) -> None:
        for graha in Graha:
            assert graha in EXALTATION

    def test_own_signs_defined_for_all(self) -> None:
        for graha in Graha:
            assert graha in OWN_SIGNS

    def test_mool_trikona_defined_for_all(self) -> None:
        for graha in Graha:
            assert graha in MOOL_TRIKONA

    def test_nodes_have_no_own_sign(self) -> None:
        assert OWN_SIGNS[Graha.RAHU] == ()
        assert OWN_SIGNS[Graha.KETU] == ()

    def test_nodes_have_no_mool_trikona(self) -> None:
        assert MOOL_TRIKONA[Graha.RAHU] is None
        assert MOOL_TRIKONA[Graha.KETU] is None


class TestClassifyDignity:
    def test_sun_in_aries_is_exalted(self) -> None:
        status = classify_dignity(Graha.SUN, 0, 10.0)
        assert status.is_exalted
        assert "exalted" in status.states
        assert status.primary == "exalted"

    def test_sun_in_libra_is_debilitated(self) -> None:
        status = classify_dignity(Graha.SUN, 6, 10.0)
        assert status.is_debilitated
        assert status.primary == "debilitated"

    def test_sun_in_leo_is_own_sign(self) -> None:
        status = classify_dignity(Graha.SUN, 4, 5.0)
        assert status.is_own_sign
        assert status.is_mool_trikona

        assert status.primary == "mool_trikona"

    def test_sun_in_leo_15_is_mool_trikona_and_own_sign(self) -> None:
        """Leo 15° is both own sign and Mool Trikona; primary is Mool Trikona."""
        status = classify_dignity(Graha.SUN, 4, 15.0)
        assert status.is_own_sign
        assert status.is_mool_trikona
        assert status.primary == "mool_trikona"

    def test_venus_in_virgo_is_debilitated(self) -> None:
        status = classify_dignity(Graha.VENUS, 5, 14.4)
        assert status.is_debilitated
        assert status.primary == "debilitated"

    def test_venus_in_libra_10_is_mool_trikona_and_own_sign(self) -> None:
        status = classify_dignity(Graha.VENUS, 6, 10.0)
        assert status.is_own_sign
        assert status.is_mool_trikona
        assert status.primary == "mool_trikona"

    def test_saturn_in_aries_is_debilitated(self) -> None:
        status = classify_dignity(Graha.SATURN, 0, 19.0)
        assert status.is_debilitated
        assert status.primary == "debilitated"

    def test_saturn_in_aquarius_10_is_mool_trikona_and_own_sign(self) -> None:
        status = classify_dignity(Graha.SATURN, 10, 10.0)
        assert status.is_own_sign
        assert status.is_mool_trikona
        assert status.primary == "mool_trikona"

    def test_mercury_in_virgo_17_is_mool_trikona(self) -> None:
        """Virgo 17° is in Mercury's Mool Trikona (16-20°)."""
        status = classify_dignity(Graha.MERCURY, 5, 17.0)
        assert status.is_mool_trikona
        # Also own sign (Virgo)
        assert status.is_own_sign

    def test_mercury_in_virgo_10_not_mool_trikona(self) -> None:
        """Virgo 10° is outside Mool Trikona (16-20°)."""
        status = classify_dignity(Graha.MERCURY, 5, 10.0)
        assert status.is_own_sign
        assert not status.is_mool_trikona

    def test_jupiter_in_cancer_5_is_exalted(self) -> None:
        status = classify_dignity(Graha.JUPITER, 3, 5.0)
        assert status.is_exalted

    def test_jupiter_in_sagittarius_5_is_mool_trikona_and_own_sign(self) -> None:
        status = classify_dignity(Graha.JUPITER, 8, 5.0)
        assert status.is_own_sign
        assert status.is_mool_trikona
        assert status.primary == "mool_trikona"

    def test_moon_in_taurus_2_not_mool_trikona(self) -> None:
        """Moon Mool Trikona starts at Taurus 4°."""
        status = classify_dignity(Graha.MOON, 1, 2.0)
        assert status.is_exalted
        assert not status.is_mool_trikona

    def test_moon_in_taurus_10_is_exalted_and_mool_trikona(self) -> None:
        status = classify_dignity(Graha.MOON, 1, 10.0)
        assert status.is_exalted
        assert status.is_mool_trikona
        assert status.primary == "mool_trikona"

    def test_invalid_sign_index_raises(self) -> None:
        with pytest.raises(ValueError):
            classify_dignity(Graha.SUN, 12, 0.0)

    def test_invalid_degree_raises(self) -> None:
        with pytest.raises(ValueError):
            classify_dignity(Graha.SUN, 0, 30.0)
        with pytest.raises(ValueError):
            classify_dignity(Graha.SUN, 0, -1.0)


class TestTestProfileDignity:
    """Pinned to the Phase 3.12 golden snapshot chart."""

    def test_sun_is_neutral(self, chart: D1Chart) -> None:
        sun = chart.planets[Graha.SUN].dignity
        assert sun.is_neutral
        assert sun.primary == "neutral"

    def test_moon_is_neutral(self, chart: D1Chart) -> None:
        moon = chart.planets[Graha.MOON].dignity
        assert moon.is_neutral

    def test_mars_is_neutral(self, chart: D1Chart) -> None:
        mars = chart.planets[Graha.MARS].dignity
        assert mars.is_neutral

    def test_mercury_is_neutral(self, chart: D1Chart) -> None:
        mercury = chart.planets[Graha.MERCURY].dignity
        assert mercury.is_neutral

    def test_jupiter_is_neutral(self, chart: D1Chart) -> None:
        jupiter = chart.planets[Graha.JUPITER].dignity
        assert jupiter.is_neutral

    def test_venus_is_debilitated(self, chart: D1Chart) -> None:
        venus = chart.planets[Graha.VENUS].dignity
        assert venus.is_debilitated
        assert venus.primary == "debilitated"

    def test_saturn_is_debilitated(self, chart: D1Chart) -> None:
        saturn = chart.planets[Graha.SATURN].dignity
        assert saturn.is_debilitated
        assert saturn.primary == "debilitated"

    def test_rahu_is_neutral(self, chart: D1Chart) -> None:
        rahu = chart.planets[Graha.RAHU].dignity
        assert rahu.is_neutral

    def test_ketu_is_neutral(self, chart: D1Chart) -> None:
        ketu = chart.planets[Graha.KETU].dignity
        assert ketu.is_neutral


class TestDignityInChart:
    def test_all_planets_have_dignity(self, chart: D1Chart) -> None:
        for graha in Graha:
            assert chart.planets[graha].dignity is not None

    def test_dignity_sign_matches_planet_sign(self, chart: D1Chart) -> None:
        for graha in Graha:
            planet = chart.planets[graha]
            assert planet.dignity.sign_index == planet.sign_index
            assert planet.dignity.sign_name == planet.sign_name
            assert planet.dignity.degree_in_sign == planet.degree_in_sign