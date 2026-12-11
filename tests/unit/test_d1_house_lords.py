"""House lord tests.

Pinned to the test profile's Cancer Ascendant and the classical
Parashari sign rulership table.

House lords for Cancer Ascendant:
- House 1: Cancer → Moon
- House 2: Leo → Sun
- House 3: Virgo → Mercury
- House 4: Libra → Venus
- House 5: Scorpio → Mars
- House 6: Sagittarius → Jupiter
- House 7: Capricorn → Saturn
- House 8: Aquarius → Saturn
- House 9: Pisces → Jupiter
- House 10: Aries → Mars
- House 11: Taurus → Venus
- House 12: Gemini → Mercury
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


# Phase 3.12 golden snapshot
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

EXPECTED_LORDS = {
    1: "Moon",
    2: "Sun",
    3: "Mercury",
    4: "Venus",
    5: "Mars",
    6: "Jupiter",
    7: "Saturn",
    8: "Saturn",
    9: "Jupiter",
    10: "Mars",
    11: "Venus",
    12: "Mercury",
}


def _ascendant() -> AscendantResult:
    sign = longitude_to_sign(ASC_LONGITUDE)
    return AscendantResult(
        longitude=ASC_LONGITUDE,
        sign_index=sign.sign_index,
        degree_in_sign=sign.degree_in_sign,
        mc_longitude=21.191046,
    )


@pytest.fixture
def chart() -> D1Chart:
    return build_d1_chart(_ascendant(), POSITIONS, RETROGRADES)


class TestHouseLords:
    @pytest.mark.parametrize("house_number,expected_lord", list(EXPECTED_LORDS.items()))
    def test_house_lord(
        self, chart: D1Chart, house_number: int, expected_lord: str
    ) -> None:
        info = chart.houses[house_number]
        assert info.house_lord == expected_lord, (
            f"House {house_number} ({info.sign_name}): "
            f"expected lord {expected_lord}, got {info.house_lord}"
        )

    def test_all_houses_have_lords(self, chart: D1Chart) -> None:
        for h in range(1, 13):
            assert chart.houses[h].house_lord != "", (
                f"House {h} has no lord"
            )

    def test_lords_are_valid_planets(self, chart: D1Chart) -> None:
        valid = {g.name.title() for g in Graha}
        for h in range(1, 13):
            lord = chart.houses[h].house_lord
            assert lord in valid, f"House {h} lord {lord!r} is not a valid graha"

    def test_rahu_ketu_never_rule(self, chart: D1Chart) -> None:
        """Rahu and Ketu do not rule signs in classical Parashari."""
        for h in range(1, 13):
            lord = chart.houses[h].house_lord
            assert lord not in ("RAHU", "KETU"), (
                f"House {h} lord is {lord} — nodes do not rule signs"
            )


class TestHouseLordConsistency:
    def test_lord_matches_sign_table(self, chart: D1Chart) -> None:
        """Each house's lord must equal SIGN_LORDS[sign_index]."""
        from app.domain.veda.sign import SIGN_LORDS
        for h in range(1, 13):
            info = chart.houses[h]
            assert info.house_lord == SIGN_LORDS[info.sign_index]

    def test_same_sign_means_same_lord(self, chart: D1Chart) -> None:
        """Any two houses with the same sign index must have the same lord."""
        lords_by_sign: dict[int, str] = {}
        for h in range(1, 13):
            info = chart.houses[h]
            if info.sign_index in lords_by_sign:
                assert info.house_lord == lords_by_sign[info.sign_index]
            else:
                lords_by_sign[info.sign_index] = info.house_lord


class TestLordDerivedQueries:
    """Verify that a graha can be looked up by the houses it rules.

    This is the foundation for Phase 4.4's downstream use: yogas
    that depend on a planet ruling two houses, dasha interpretation,
    and relationship analysis.
    """

    def test_houses_ruled_by_moon(self, chart: D1Chart) -> None:
        """Moon rules Cancer (House 1) only."""
        houses = [
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Moon"
        ]
        assert houses == [1]

    def test_houses_ruled_by_mars(self, chart: D1Chart) -> None:
        """Mars rules Scorpio (House 5) and Aries (House 10)."""
        houses = sorted(
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Mars"
        )
        assert houses == [5, 10]

    def test_houses_ruled_by_saturn(self, chart: D1Chart) -> None:
        """Saturn rules Capricorn (House 7) and Aquarius (House 8)."""
        houses = sorted(
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Saturn"
        )
        assert houses == [7, 8]

    def test_houses_ruled_by_jupiter(self, chart: D1Chart) -> None:
        """Jupiter rules Sagittarius (House 6) and Pisces (House 9)."""
        houses = sorted(
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Jupiter"
        )
        assert houses == [6, 9]

    def test_sun_rules_exactly_one_house(self, chart: D1Chart) -> None:
        """Sun rules Leo only (House 2)."""
        houses = [
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Sun"
        ]
        assert houses == [2]

    def test_moon_rules_exactly_one_house(self, chart: D1Chart) -> None:
        houses = [
            h for h in range(1, 13)
            if chart.houses[h].house_lord == "Moon"
        ]
        assert houses == [1]