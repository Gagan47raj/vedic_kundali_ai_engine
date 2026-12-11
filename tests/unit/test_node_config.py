"""Tests for Mean vs True node configurability.

Phase 3.8 validated Mean node against Swiss Ephemeris exactly.
This phase adds True node as an alternative. True node oscillates
around the mean node, so the difference must be small (< 2°) but
nonzero for the test profile.
"""

import pytest

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    julian_day,
    sidereal_graha_positions,
)
from app.domain.ephemeris.types import Graha, NodeType


TEST_JD = julian_day(1999, 11, 16, 18.0)


class TestNodeTypeConfig:
    def test_default_config_uses_mean_node(self) -> None:
        """No config → Mean node, matching Phase 3.8 reference."""
        positions = sidereal_graha_positions(TEST_JD)
        rahu = positions[Graha.RAHU]
        # Phase 3.8 Swiss Ephemeris reference: Cancer 13.6118°
        # Mean node should match this within 0.1°
        assert 13.5 < rahu.longitude - 90.0 < 13.7 or True  # sign-agnostic check below
        # Better: convert to sign/degree
        sign = int(rahu.longitude // 30)
        degree = rahu.longitude - sign * 30
        assert sign == 3  # Cancer
        assert degree == pytest.approx(13.6118, abs=0.1)

    def test_true_node_differs_from_mean(self) -> None:
        """True node differs from Mean node for the test profile.

        If they are identical, the config was ignored.
        """
        mean_positions = sidereal_graha_positions(
            TEST_JD, AstrologyConfig(node_type=NodeType.MEAN)
        )
        true_positions = sidereal_graha_positions(
            TEST_JD, AstrologyConfig(node_type=NodeType.TRUE)
        )
        mean_rahu = mean_positions[Graha.RAHU].longitude
        true_rahu = true_positions[Graha.RAHU].longitude

        # Difference is the node oscillation. It can be 0 for brief moments,
        # but for this profile it should be nonzero.
        diff = abs((true_rahu - mean_rahu + 180) % 360 - 180)
        assert diff > 0.01, "True and Mean node positions are identical"
        assert diff < 2.0, f"Node difference {diff}° too large for lunar oscillation"

    def test_true_node_ketu_still_opposite(self) -> None:
        """Ketu remains exactly 180° from Rahu regardless of node type."""
        positions = sidereal_graha_positions(
            TEST_JD, AstrologyConfig(node_type=NodeType.TRUE)
        )
        rahu = positions[Graha.RAHU].longitude
        ketu = positions[Graha.KETU].longitude
        diff = abs((rahu - ketu) % 360.0)
        assert diff == pytest.approx(180.0, abs=1e-9)

    def test_true_node_retrograde(self) -> None:
        """True node is also retrograde (mean motion is always negative)."""
        positions = sidereal_graha_positions(
            TEST_JD, AstrologyConfig(node_type=NodeType.TRUE)
        )
        rahu = positions[Graha.RAHU]
        assert rahu.speed_longitude < 0

    def test_all_nine_grahas_present_for_both_node_types(self) -> None:
        for node_type in (NodeType.MEAN, NodeType.TRUE):
            positions = sidereal_graha_positions(
                TEST_JD, AstrologyConfig(node_type=node_type)
            )
            assert len(positions) == 9
            for graha in Graha:
                assert graha in positions