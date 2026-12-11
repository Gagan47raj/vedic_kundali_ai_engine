"""Combustion classification tests.

Test profile combustion (from Phase 3.12 golden snapshot):
- Sun at 210.0785°: not combust (combusting body)
- Moon at 304.3848°: separation 94.31°, orb 12° → not combust
- Mars at 268.8870°: separation 58.81°, orb 17° → not combust
- Mercury at 208.1313°: separation 1.95°, orb 12° (retro) → COMBUST
- Jupiter at 3.0677°: separation 152.99°, orb 11° → not combust
- Venus at 164.4038°: separation 45.68°, orb 10° → not combust
- Saturn at 19.0343°: separation 168.96°, orb 15° → not combust
- Rahu at 103.6118°: node, not subject to combustion
- Ketu at 283.6118°: node, not subject to combustion
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.combustion import (
    COMBUSTION_ORBS,
    _orb_for,
    classify_combustion,
)
from app.domain.veda.sign import longitude_to_sign


SUN_LON = 210.078549
ASC_LONGITUDE = 114.837027

POSITIONS = {
    Graha.SUN: PlanetPosition(SUN_LON, 0.0, 1.0, 1.007717),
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


class TestCombustionOrbs:
    def test_mercury_retrograde_orb_is_tighter(self) -> None:
        assert _orb_for(Graha.MERCURY, is_retrograde=True) == 12.0
        assert _orb_for(Graha.MERCURY, is_retrograde=False) == 14.0

    def test_venus_retrograde_orb_is_tighter(self) -> None:
        assert _orb_for(Graha.VENUS, is_retrograde=True) == 8.0
        assert _orb_for(Graha.VENUS, is_retrograde=False) == 10.0

    def test_moon_orb_is_12(self) -> None:
        assert _orb_for(Graha.MOON, is_retrograde=False) == 12.0

    def test_sun_orb_is_zero(self) -> None:
        assert _orb_for(Graha.SUN, is_retrograde=False) == 0.0

    def test_node_orb_is_zero(self) -> None:
        assert _orb_for(Graha.RAHU, is_retrograde=True) == 0.0
        assert _orb_for(Graha.KETU, is_retrograde=True) == 0.0


class TestSunNotCombust:
    def test_sun_never_combust(self) -> None:
        status = classify_combustion(Graha.SUN, SUN_LON, SUN_LON, False)
        assert status.is_combust is False
        assert "combusting body" in status.reason


class TestNodesNotCombust:
    @pytest.mark.parametrize("graha", [Graha.RAHU, Graha.KETU])
    def test_node_never_combust(self, graha: Graha) -> None:
        status = classify_combustion(graha, SUN_LON + 2.0, SUN_LON, True)
        assert status.is_combust is False
        assert "node" in status.reason.lower()


class TestMercuryCombustion:
    def test_mercury_combust_retrograde(self) -> None:
        # Mercury at 208.13°, Sun at 210.08°, separation 1.95°, orb 12°
        status = classify_combustion(Graha.MERCURY, 208.131337, SUN_LON, True)
        assert status.is_combust is True
        assert status.separation == pytest.approx(1.947, abs=0.01)
        assert status.orb == 12.0

    def test_mercury_at_orb_boundary_not_combust(self) -> None:
        """Exactly at 12.0° separation with retrograde: not combust (strict <)."""
        mercury_lon = (SUN_LON + 12.0) % 360.0
        status = classify_combustion(Graha.MERCURY, mercury_lon, SUN_LON, True)
        assert status.is_combust is False

    def test_mercury_just_inside_orb_combust(self) -> None:
        mercury_lon = (SUN_LON + 11.9) % 360.0
        status = classify_combustion(Graha.MERCURY, mercury_lon, SUN_LON, True)
        assert status.is_combust is True

    def test_mercury_direct_orb_14(self) -> None:
        """Direct Mercury at 13.5° from Sun: within 14° → combust."""
        mercury_lon = (SUN_LON + 13.5) % 360.0
        status = classify_combustion(Graha.MERCURY, mercury_lon, SUN_LON, False)
        assert status.is_combust is True
        assert status.orb == 14.0


class TestVenusCombustion:
    def test_venus_retrograde_orb_8(self) -> None:
        venus_lon = (SUN_LON + 7.5) % 360.0
        status = classify_combustion(Graha.VENUS, venus_lon, SUN_LON, True)
        assert status.is_combust is True
        assert status.orb == 8.0

    def test_venus_direct_orb_10(self) -> None:
        venus_lon = (SUN_LON + 9.5) % 360.0
        status = classify_combustion(Graha.VENUS, venus_lon, SUN_LON, False)
        assert status.is_combust is True
        assert status.orb == 10.0

    def test_venus_at_orb_boundary_direct_not_combust(self) -> None:
        venus_lon = (SUN_LON + 10.0) % 360.0
        status = classify_combustion(Graha.VENUS, venus_lon, SUN_LON, False)
        assert status.is_combust is False


class TestCircularSeparation:
    def test_wraparound_across_zero(self) -> None:
        """Planet at 1° and Sun at 359°: separation 2°, not 358°."""
        status = classify_combustion(Graha.MOON, 1.0, 359.0, False)
        assert status.separation == pytest.approx(2.0, abs=1e-6)

    def test_exact_opposition_separation_180(self) -> None:
        status = classify_combustion(Graha.MOON, 30.0, 210.0, False)
        assert status.separation == pytest.approx(180.0, abs=1e-6)


class TestTestProfileCombustion:
    def test_mercury_is_combust(self, chart: D1Chart) -> None:
        mercury = chart.planets[Graha.MERCURY]
        assert mercury.combustion.is_combust is True
        assert mercury.combustion.separation == pytest.approx(1.947, abs=0.01)
        assert mercury.combustion.orb == 12.0

    def test_moon_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.MOON].combustion.is_combust is False

    def test_mars_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.MARS].combustion.is_combust is False

    def test_jupiter_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.JUPITER].combustion.is_combust is False

    def test_venus_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.VENUS].combustion.is_combust is False

    def test_saturn_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.SATURN].combustion.is_combust is False

    def test_sun_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.SUN].combustion.is_combust is False

    def test_rahu_ketu_not_combust(self, chart: D1Chart) -> None:
        assert chart.planets[Graha.RAHU].combustion.is_combust is False
        assert chart.planets[Graha.KETU].combustion.is_combust is False

    def test_exactly_one_combust_planet(self, chart: D1Chart) -> None:
        combust = [
            g for g in Graha if chart.planets[g].combustion.is_combust
        ]
        assert combust == [Graha.MERCURY]