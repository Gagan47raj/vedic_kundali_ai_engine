"""Classical Ashtakavarga bindu contribution tables.

Each entry: for a given planet (whose BAV is being computed),
which houses (1-12) from each reference point contribute a bindu.

Source: B.V. Raman, "Ashtakavarga System of Prediction" (1981).
Reference points: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Lagna.
"""

from app.domain.ephemeris.types import Graha


# The eight reference points (Graha + Lagna)
REFERENCE_POINTS: tuple[str, ...] = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Lagna",
)


# For each planet, a dict mapping reference -> frozenset of 1-based houses.
# These are the classical tables. Do not modify without re-validating
# against Raman (1981) and checking the 48-per-planet checksum.
BINDU_TABLES: dict[Graha, dict[str, frozenset[int]]] = {
    Graha.SUN: {
        "Sun": frozenset({1, 2, 4, 7, 8, 9, 10, 11}),
        "Moon": frozenset({3, 6, 10, 11}),
        "Mars": frozenset({1, 2, 4, 7, 8, 9, 10, 11}),
        "Mercury": frozenset({3, 5, 6, 9, 10, 11, 12}),
        "Jupiter": frozenset({5, 6, 9, 11}),
        "Venus": frozenset({6, 7, 12}),
        "Saturn": frozenset({1, 2, 4, 7, 8, 9, 10, 11}),
        "Lagna": frozenset({3, 4, 6, 10, 11, 12}),
    },
    Graha.MOON: {
        "Sun": frozenset({3, 6, 7, 8, 10, 11}),
        "Moon": frozenset({1, 3, 6, 7, 10, 11}),
        "Mars": frozenset({2, 3, 5, 6, 9, 10, 11}),
        "Mercury": frozenset({1, 3, 4, 5, 7, 8, 10, 11}),
        "Jupiter": frozenset({1, 4, 7, 8, 10, 11, 12}),
        "Venus": frozenset({3, 4, 5, 7, 9, 10, 11}),
        "Saturn": frozenset({3, 5, 6, 11}),
        "Lagna": frozenset({3, 6, 10, 11}),
    },
    Graha.MARS: {
        "Sun": frozenset({3, 5, 6, 10, 11}),
        "Moon": frozenset({3, 6, 11}),
        "Mars": frozenset({1, 2, 4, 7, 8, 10, 11}),
        "Mercury": frozenset({3, 5, 6, 11}),
        "Jupiter": frozenset({6, 10, 11, 12}),
        "Venus": frozenset({6, 8, 11, 12}),
        "Saturn": frozenset({1, 4, 7, 8, 9, 10, 11}),
        "Lagna": frozenset({1, 3, 6, 10, 11}),
    },
    Graha.MERCURY: {
        "Sun": frozenset({5, 6, 9, 11, 12}),
        "Moon": frozenset({2, 4, 6, 8, 10, 11}),
        "Mars": frozenset({1, 2, 4, 7, 8, 9, 10, 11}),
        "Mercury": frozenset({1, 3, 5, 6, 9, 10, 11, 12}),
        "Jupiter": frozenset({6, 8, 11, 12}),
        "Venus": frozenset({1, 2, 3, 4, 5, 8, 9, 11}),
        "Saturn": frozenset({1, 2, 4, 7, 8, 9, 10, 11}),
        "Lagna": frozenset({1, 2, 4, 6, 8, 10, 11}),
    },
    Graha.JUPITER: {
        "Sun": frozenset({1, 2, 3, 4, 7, 8, 9, 10, 11}),
        "Moon": frozenset({2, 5, 7, 9, 11}),
        "Mars": frozenset({1, 2, 4, 7, 8, 10, 11}),
        "Mercury": frozenset({1, 2, 4, 5, 6, 9, 10, 11}),
        "Jupiter": frozenset({1, 2, 3, 4, 7, 8, 10, 11}),
        "Venus": frozenset({2, 5, 6, 9, 10, 11}),
        "Saturn": frozenset({3, 5, 6, 12}),
        "Lagna": frozenset({1, 2, 4, 5, 6, 7, 9, 10, 11}),
    },
    Graha.VENUS: {
        "Sun": frozenset({8, 11, 12}),
        "Moon": frozenset({1, 2, 3, 4, 5, 8, 9, 11, 12}),
        "Mars": frozenset({3, 5, 6, 9, 11, 12}),
        "Mercury": frozenset({3, 5, 6, 9, 11}),
        "Jupiter": frozenset({5, 8, 9, 10, 11}),
        "Venus": frozenset({1, 2, 3, 4, 5, 8, 9, 10, 11}),
        "Saturn": frozenset({3, 4, 5, 8, 9, 10, 11}),
        "Lagna": frozenset({1, 2, 3, 4, 5, 8, 9, 11}),
    },
    Graha.SATURN: {
        "Sun": frozenset({1, 2, 4, 7, 8, 10, 11}),
        "Moon": frozenset({3, 6, 11}),
        "Mars": frozenset({3, 5, 6, 10, 11, 12}),
        "Mercury": frozenset({6, 8, 9, 10, 11, 12}),
        "Jupiter": frozenset({5, 6, 11, 12}),
        "Venus": frozenset({6, 11, 12}),
        "Saturn": frozenset({3, 5, 6, 11}),
        "Lagna": frozenset({1, 3, 4, 6, 10, 11}),
    },
}