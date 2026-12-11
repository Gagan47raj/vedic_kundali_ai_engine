"""Whole Sign house mapping tests.

Pinned to the Phase 4.1 sign assignments and the Phase 3.12 golden
snapshot Ascendant (Cancer 24.837°, sign index 3).

House assignments for the test profile:
- Ascendant: Cancer (3) → House 1
- Sun: Scorpio (7) → House 5
- Moon: Aquarius (10) → House 8
- Mars: Sagittarius (8) → House 6
- Mercury: Libra (6) → House 4
- Jupiter: Aries (0) → House 10
- Venus: Virgo (5) → House 3
- Saturn: Aries (0) → House 10
- Rahu: Cancer (3) → House 1
- Ketu: Capricorn (9) → House 7
"""

import pytest

from app.domain.charts.d1 import (
    HousePlacement,
    house_for_sign,
    house_placement,
    house_sign_table,
)


# Golden snapshot values from Phase 3.12
ASCENDANT_SIGN_INDEX = 3  # Cancer

GRAHA_LONGITUDES = {
    "SUN": 210.078549,
    "MOON": 304.384765,
    "MARS": 268.887028,
    "MERCURY": 208.131337,
    "JUPITER": 3.067722,
    "VENUS": 164.403784,
    "SATURN": 19.034319,
    "RAHU": 103.611808,
    "KETU": 283.611808,
}

EXPECTED_HOUSES = {
    "SUN": 5,
    "MOON": 8,
    "MARS": 6,
    "MERCURY": 4,
    "JUPITER": 10,
    "VENUS": 3,
    "SATURN": 10,
    "RAHU": 1,
    "KETU": 7,
}

EXPECTED_SIGNS = {
    "SUN": 7,      # Scorpio
    "MOON": 10,    # Aquarius
    "MARS": 8,     # Sagittarius
    "MERCURY": 6,  # Libra
    "JUPITER": 0,  # Aries
    "VENUS": 5,    # Virgo
    "SATURN": 0,   # Aries
    "RAHU": 3,     # Cancer
    "KETU": 9,     # Capricorn
}


class TestHouseForSign:
    def test_ascendant_sign_is_house_1(self) -> None:
        assert house_for_sign(3, 3) == 1

    def test_next_sign_is_house_2(self) -> None:
        assert house_for_sign(4, 3) == 2

    def test_wraparound_from_pisces_to_aries(self) -> None:
        """If Asc is Pisces (11), Aries (0) is House 2."""
        assert house_for_sign(0, 11) == 2

    def test_wraparound_full_cycle(self) -> None:
        """Asc Gemini (2): Pisces (11) should be House 10."""
        assert house_for_sign(11, 2) == 10

    def test_all_twelve_houses_for_asc_cancer(self) -> None:
        expected = {
            3: 1, 4: 2, 5: 3, 6: 4, 7: 5, 8: 6,
            9: 7, 10: 8, 11: 9, 0: 10, 1: 11, 2: 12,
        }
        for sign_index, expected_house in expected.items():
            assert house_for_sign(sign_index, 3) == expected_house, (
                f"Sign {sign_index} should be house {expected_house}"
            )

    def test_invalid_sign_raises(self) -> None:
        with pytest.raises(ValueError):
            house_for_sign(12, 3)
        with pytest.raises(ValueError):
            house_for_sign(-1, 3)

    def test_invalid_ascendant_sign_raises(self) -> None:
        with pytest.raises(ValueError):
            house_for_sign(3, 12)
        with pytest.raises(ValueError):
            house_for_sign(3, -1)


class TestHousePlacement:
    def test_returns_house_placement(self) -> None:
        hp = house_placement(210.078549, ASCENDANT_SIGN_INDEX)
        assert isinstance(hp, HousePlacement)

    def test_sun_placement(self) -> None:
        hp = house_placement(210.078549, ASCENDANT_SIGN_INDEX)
        assert hp.house_number == 5
        assert hp.sign_index == 7
        assert hp.sign_name == "Scorpio"
        assert hp.degree_in_sign == pytest.approx(0.078549, abs=1e-6)

    def test_moon_placement(self) -> None:
        hp = house_placement(304.384765, ASCENDANT_SIGN_INDEX)
        assert hp.house_number == 8
        assert hp.sign_index == 10
        assert hp.sign_name == "Aquarius"

    def test_jupiter_and_saturn_share_house_10(self) -> None:
        """Both are in Aries (sign 0), which is House 10."""
        jup = house_placement(GRAHA_LONGITUDES["JUPITER"], ASCENDANT_SIGN_INDEX)
        sat = house_placement(GRAHA_LONGITUDES["SATURN"], ASCENDANT_SIGN_INDEX)
        assert jup.house_number == 10
        assert sat.house_number == 10
        assert jup.sign_index == sat.sign_index == 0

    def test_rahu_in_first_house(self) -> None:
        """Rahu is in Cancer, same sign as Ascendant → House 1."""
        hp = house_placement(GRAHA_LONGITUDES["RAHU"], ASCENDANT_SIGN_INDEX)
        assert hp.house_number == 1
        assert hp.sign_index == 3


class TestTestProfileHouseAssignments:
    """Pinned: all nine grahas must have the expected house and sign."""

    @pytest.mark.parametrize("graha_name", list(GRAHA_LONGITUDES.keys()))
    def test_graha_house_and_sign(self, graha_name: str) -> None:
        longitude = GRAHA_LONGITUDES[graha_name]
        hp = house_placement(longitude, ASCENDANT_SIGN_INDEX)
        assert hp.house_number == EXPECTED_HOUSES[graha_name], (
            f"{graha_name}: expected house {EXPECTED_HOUSES[graha_name]}, "
            f"got {hp.house_number}"
        )
        assert hp.sign_index == EXPECTED_SIGNS[graha_name], (
            f"{graha_name}: expected sign {EXPECTED_SIGNS[graha_name]}, "
            f"got {hp.sign_index}"
        )


class TestHouseSignTable:
    def test_returns_twelve_houses(self) -> None:
        table = house_sign_table(ASCENDANT_SIGN_INDEX)
        assert len(table) == 12
        assert set(table.keys()) == set(range(1, 13))

    def test_cancer_ascendant_table(self) -> None:
        table = house_sign_table(3)
        expected = {
            1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8,
            7: 9, 8: 10, 9: 11, 10: 0, 11: 1, 12: 2,
        }
        assert table == expected

    def test_all_signs_assigned_exactly_once(self) -> None:
        table = house_sign_table(ASCENDANT_SIGN_INDEX)
        assert sorted(table.values()) == list(range(12))

    def test_invalid_ascendant_sign_raises(self) -> None:
        with pytest.raises(ValueError):
            house_sign_table(12)