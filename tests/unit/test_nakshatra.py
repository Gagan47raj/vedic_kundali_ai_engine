"""Nakshatra and Pada tests pinned to published reference data.

The test profile's Moon (from Phase 3.8 Swiss Ephemeris reference) is
at Aquarius 4.3848° = absolute longitude 304.3848°.

Dhanishta spans 293°20′ to 306°40′. Pada 4 spans Aquarius 3°20′ to
6°40′ (303.333° to 306.667°). The Moon at 304.3848° is in Dhanishta,
Pada 4.
"""

import pytest

from app.domain.veda.nakshatra import (
    NAKSHATRA_LORDS,
    NAKSHATRA_NAMES,
    NAKSHATRA_WIDTH,
    PADA_WIDTH,
    longitude_to_nakshatra,
)


class TestWidths:
    def test_nakshatra_width(self) -> None:
        assert NAKSHATRA_WIDTH == pytest.approx(13.333333, abs=1e-5)

    def test_pada_width(self) -> None:
        assert PADA_WIDTH == pytest.approx(3.333333, abs=1e-5)

    def test_27_nakshatras(self) -> None:
        assert len(NAKSHATRA_NAMES) == 27
        assert len(NAKSHATRA_LORDS) == 27


class TestTestProfileMoon:
    """Pinned to the Phase 3.8 Swiss Ephemeris reference.

    Moon: Aquarius 4.3848° = 304.3848° absolute.
    Expected: Dhanishta (index 22), Pada 4.
    """

    MOON_LONGITUDE = 304.3848  # Aquarius 4.3848°

    def test_nakshatra_is_dhanishta(self) -> None:
        result = longitude_to_nakshatra(self.MOON_LONGITUDE)
        assert result.nakshatra_index == 22
        assert result.nakshatra_name == "Dhanishta"

    def test_pada_is_four(self) -> None:
        """Dhanishta Pada 4 spans Aquarius 3°20′–6°40′ (303.333°–306.667°)."""
        result = longitude_to_nakshatra(self.MOON_LONGITUDE)
        assert result.pada == 4, (
            f"Moon at {self.MOON_LONGITUDE}° should be Dhanishta Pada 4, "
            f"got Pada {result.pada}"
        )

    def test_lord_is_mars(self) -> None:
        result = longitude_to_nakshatra(self.MOON_LONGITUDE)
        assert result.lord == "Mars"


class TestBoundaryConditions:
    def test_zero_longitude_is_ashwini_pada_1(self) -> None:
        result = longitude_to_nakshatra(0.0)
        assert result.nakshatra_name == "Ashwini"
        assert result.pada == 1

    def test_just_before_boundary_stays_in_previous(self) -> None:
        """13.3333° - 0.0001° is still Ashwini Pada 4."""
        result = longitude_to_nakshatra(NAKSHATRA_WIDTH - 0.0001)
        assert result.nakshatra_name == "Ashwini"
        assert result.pada == 4

    def test_exact_boundary_moves_to_next(self) -> None:
        """Exactly 13.3333° is Bharani Pada 1."""
        result = longitude_to_nakshatra(NAKSHATRA_WIDTH)
        assert result.nakshatra_name == "Bharani"
        assert result.pada == 1

    def test_359_degrees_is_revati_pada_4(self) -> None:
        result = longitude_to_nakshatra(359.0)
        assert result.nakshatra_name == "Revati"
        assert result.pada == 4

    def test_360_normalizes_to_zero(self) -> None:
        result = longitude_to_nakshatra(360.0)
        assert result.nakshatra_name == "Ashwini"
        assert result.pada == 1

    def test_negative_longitude_normalizes(self) -> None:
        """-1° normalizes to 359°, which is Revati."""
        result = longitude_to_nakshatra(-1.0)
        assert result.nakshatra_name == "Revati"


class TestDhanishtaPadaBoundaries:
    """Verify the four Dhanishta padas explicitly.

    Dhanishta spans 293°20′ to 306°40′ (293.333° to 306.667°).
    """

    def test_pada_1_start(self) -> None:
        result = longitude_to_nakshatra(293.3334)  # just after start
        assert result.nakshatra_name == "Dhanishta"
        assert result.pada == 1

    def test_pada_2_start(self) -> None:
        result = longitude_to_nakshatra(296.6667)  # Capricorn 26°40′
        assert result.nakshatra_name == "Dhanishta"
        assert result.pada == 2

    def test_pada_3_start(self) -> None:
        result = longitude_to_nakshatra(300.0001)  # Aquarius 0°00′
        assert result.nakshatra_name == "Dhanishta"
        assert result.pada == 3

    def test_pada_4_start(self) -> None:
        result = longitude_to_nakshatra(303.3334)  # Aquarius 3°20′
        assert result.nakshatra_name == "Dhanishta"
        assert result.pada == 4


class TestDegreeInNakshatra:
    def test_moon_degree_in_nakshatra(self) -> None:
        """Moon at 304.3848°: 304.3848 - 293.3333 = 11.0515° into Dhanishta."""
        result = longitude_to_nakshatra(304.3848)
        expected = 304.3848 - (22 * NAKSHATRA_WIDTH)
        assert result.degree_in_nakshatra == pytest.approx(expected, abs=1e-6)

    def test_degree_in_range(self) -> None:
        for lon in [0.0, 45.0, 180.0, 304.3848, 359.999]:
            result = longitude_to_nakshatra(lon)
            assert 0.0 <= result.degree_in_nakshatra < NAKSHATRA_WIDTH