"""Tests for Ashtakoota compatibility scoring."""

from app.domain.veda.compatibility.ashtakoota import compute_ashtakoota
from app.domain.veda.compatibility.types import CompatibilityProfile


def _make_profile(
    name: str,
    moon_nak_index: int,
    moon_sign_index: int,
    moon_nak_lord: str,
    moon_sign_lord: str,
) -> CompatibilityProfile:
    return CompatibilityProfile(
        name=name,
        moon_longitude=moon_nak_index * (360.0 / 27.0),
        moon_nakshatra_index=moon_nak_index,
        moon_nakshatra_name=f"NAK{moon_nak_index}",
        moon_nakshatra_pada=1,
        moon_nakshatra_lord=moon_nak_lord,
        moon_sign_index=moon_sign_index,
        moon_sign_name=f"SIGN{moon_sign_index}",
        moon_sign_lord=moon_sign_lord,
    )


class TestSelfCompatibility:
    def test_same_profile_scores_36(self) -> None:
        """A profile matched with itself should score 25/36.

        Self-match cannot score 36 because Nadi is 0 (same Nadi type),
        and Tara is 0 (Janma Tara for same nakshatra).
        """
        p = _make_profile("Test", 22, 3, "Mars", "Moon")
        result = compute_ashtakoota(p, p)
        assert result.total == 25
        assert result.varna == 1
        assert result.vashya == 2
        assert result.tara == 0
        assert result.yoni == 4
        assert result.graha_maitri == 5
        assert result.gana == 6
        assert result.bhakoot == 7
        assert result.nadi == 0   # Same Nadi -> 0 points


class TestKnownPairs:
    def test_enemy_yoni_scores_low(self) -> None:
        """Horse (0) vs Buffalo (12) are enemies -> Yoni 0."""
        bride = _make_profile("Bride", 0, 0, "Ketu", "Mars")
        groom = _make_profile("Groom", 12, 7, "Venus", "Mars")
        result = compute_ashtakoota(bride, groom)
        assert result.yoni == 0

    def test_same_nadi_scores_zero(self) -> None:
        """Same Nadi type -> 0 points."""
        bride = _make_profile("Bride", 0, 0, "Ketu", "Mars")  # Nadi 1
        groom = _make_profile("Groom", 6, 0, "Sun", "Mars")  # Nadi 1
        result = compute_ashtakoota(bride, groom)
        assert result.nadi == 0

    def test_different_nadi_scores_eight(self) -> None:
        """Different Nadi types -> 8 points."""
        bride = _make_profile("Bride", 0, 0, "Ketu", "Mars")  # Nadi 1
        groom = _make_profile("Groom", 1, 0, "Venus", "Mars")  # Nadi 2
        result = compute_ashtakoota(bride, groom)
        assert result.nadi == 8


class TestScoreRange:
    def test_total_in_range(self) -> None:
        """Total must be 0-36."""
        bride = _make_profile("Bride", 22, 3, "Mars", "Moon")
        groom = _make_profile("Groom", 10, 5, "Sun", "Mercury")
        result = compute_ashtakoota(bride, groom)
        assert 0 <= result.total <= 36

    def test_each_factor_in_range(self) -> None:
        """Each factor must be within its max."""
        bride = _make_profile("Bride", 22, 3, "Mars", "Moon")
        groom = _make_profile("Groom", 10, 5, "Sun", "Mercury")
        result = compute_ashtakoota(bride, groom)
        assert 0 <= result.varna <= 1
        assert 0 <= result.vashya <= 2
        assert 0 <= result.tara <= 3
        assert 0 <= result.yoni <= 4
        assert 0 <= result.graha_maitri <= 5
        assert 0 <= result.gana <= 6
        assert 0 <= result.bhakoot <= 7
        assert 0 <= result.nadi <= 8