"""Sign mapping tests.

Pinned to the Phase 3.8 Swiss Ephemeris reference for the test profile:
- Sun: 210.0785° → Scorpio 0.0785°
- Moon: 304.3848° → Aquarius 4.3848°
- Ascendant: ~125° → Leo ~5°
"""

import pytest

from app.domain.veda.sign import (
    SIGN_LORDS,
    SIGN_NAMES,
    SIGN_NAMES_SANSKRIT,
    SIGN_WIDTH,
    longitude_to_sign,
    sign_lord,
)


class TestConstants:
    def test_twelve_signs(self) -> None:
        assert len(SIGN_NAMES) == 12
        assert len(SIGN_NAMES_SANSKRIT) == 12
        assert len(SIGN_LORDS) == 12

    def test_sign_width(self) -> None:
        assert SIGN_WIDTH == 30.0


class TestTestProfileGrahas:
    """Pinned to the Phase 3.8 Swiss Ephemeris reference."""

    def test_sun_is_scorpio(self) -> None:
        result = longitude_to_sign(210.078549)
        assert result.sign_index == 7
        assert result.sign_name == "Scorpio"
        assert result.sign_name_sanskrit == "Vrishchika"
        assert result.degree_in_sign == pytest.approx(0.078549, abs=1e-6)

    def test_moon_is_aquarius(self) -> None:
        result = longitude_to_sign(304.384765)
        assert result.sign_index == 10
        assert result.sign_name == "Aquarius"
        assert result.sign_name_sanskrit == "Kumbha"
        assert result.degree_in_sign == pytest.approx(4.384765, abs=1e-6)

    def test_mercury_is_libra(self) -> None:
        result = longitude_to_sign(208.131337)
        assert result.sign_index == 6
        assert result.sign_name == "Libra"

    def test_venus_is_virgo(self) -> None:
        result = longitude_to_sign(164.403784)
        assert result.sign_index == 5
        assert result.sign_name == "Virgo"

    def test_mars_is_sagittarius(self) -> None:
        result = longitude_to_sign(268.887028)
        assert result.sign_index == 8
        assert result.sign_name == "Sagittarius"

    def test_jupiter_is_aries(self) -> None:
        result = longitude_to_sign(3.067722)
        assert result.sign_index == 0
        assert result.sign_name == "Aries"

    def test_saturn_is_aries(self) -> None:
        result = longitude_to_sign(19.034319)
        assert result.sign_index == 0
        assert result.sign_name == "Aries"

    def test_rahu_is_cancer(self) -> None:
        result = longitude_to_sign(103.611808)
        assert result.sign_index == 3
        assert result.sign_name == "Cancer"

    def test_ketu_is_capricorn(self) -> None:
        result = longitude_to_sign(283.611808)
        assert result.sign_index == 9
        assert result.sign_name == "Capricorn"

    def test_ascendant_is_cancer(self) -> None:
        """Ascendant from the Phase 3.12 golden snapshot is Cancer 24.837°.

        Note: An earlier Phase 3.7 draft expected Leo, but the golden
        snapshot (verified against Swiss Ephemeris) confirms Cancer.
        The Ascendant longitude is 114.837027°, sign index 3 (Cancer).
        """
        result = longitude_to_sign(114.837027)
        assert result.sign_index == 3
        assert result.sign_name == "Cancer"
        assert result.degree_in_sign == pytest.approx(24.837027, abs=1e-6)


class TestBoundaries:
    def test_zero_is_aries(self) -> None:
        result = longitude_to_sign(0.0)
        assert result.sign_index == 0
        assert result.sign_name == "Aries"
        assert result.degree_in_sign == 0.0

    def test_29_999_is_aries(self) -> None:
        result = longitude_to_sign(29.999)
        assert result.sign_index == 0
        assert result.sign_name == "Aries"
        assert result.degree_in_sign == pytest.approx(29.999, abs=1e-9)

    def test_30_is_taurus(self) -> None:
        result = longitude_to_sign(30.0)
        assert result.sign_index == 1
        assert result.sign_name == "Taurus"
        assert result.degree_in_sign == 0.0

    def test_359_999_is_pisces(self) -> None:
        result = longitude_to_sign(359.999)
        assert result.sign_index == 11
        assert result.sign_name == "Pisces"

    def test_360_normalizes_to_aries(self) -> None:
        result = longitude_to_sign(360.0)
        assert result.sign_index == 0
        assert result.sign_name == "Aries"
        assert result.degree_in_sign == 0.0

    def test_negative_normalizes(self) -> None:
        """-1° normalizes to 359° = Pisces 29°."""
        result = longitude_to_sign(-1.0)
        assert result.sign_index == 11
        assert result.sign_name == "Pisces"

    def test_negative_30_is_pisces(self) -> None:
        result = longitude_to_sign(-30.0)
        assert result.sign_index == 11
        assert result.sign_name == "Pisces"
        assert result.degree_in_sign == 0.0


class TestSignLords:
    def test_all_lords(self) -> None:
        expected = [
            "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
            "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
        ]
        for i, lord in enumerate(expected):
            assert sign_lord(i) == lord

    def test_invalid_index_raises(self) -> None:
        with pytest.raises(ValueError):
            sign_lord(12)
        with pytest.raises(ValueError):
            sign_lord(-1)