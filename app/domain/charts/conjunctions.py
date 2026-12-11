"""Planetary conjunction detection for the D1 chart.

A conjunction is two or more grahas in the same sign. This is the
Whole Sign convention: degree proximity is not required. A planet
at 0° Aries and another at 29° Aries are conjunct because they share
the sign Aries.

Three or more planets in the same sign form a stellium. The
Conjunction.is_stellium flag records this.

This module is pure analysis: it reads from a D1Chart and returns
a tuple of Conjunction objects. It does not modify the chart.
"""

from app.domain.charts.types import Conjunction, D1Chart
from app.domain.ephemeris.types import Graha


def detect_conjunctions(chart: D1Chart) -> tuple[Conjunction, ...]:
    """Return all conjunctions in the chart, ordered by sign index.

    A conjunction requires at least two grahas in the same sign.
    Empty signs and single-planet signs are skipped.

    The returned tuple is deterministic: signs are visited in
    ascending index order, and planets within each conjunction are
    sorted by Graha enum value (stable).
    """
    conjunctions: list[Conjunction] = []

    for sign_index in range(12):
        planets = chart.signs[sign_index].planets
        if len(planets) < 2:
            continue

        # Determine which house this sign occupies in the chart.
        # In Whole Sign, each sign maps to exactly one house.
        house_number = _house_for_sign(chart, sign_index)

        conjunctions.append(
            Conjunction(
                sign_index=sign_index,
                sign_name=chart.signs[sign_index].sign_name,
                house_number=house_number,
                planets=tuple(sorted(planets, key=lambda g: g.value)),
                is_stellium=len(planets) >= 3,
            )
        )

    return tuple(conjunctions)


def _house_for_sign(chart: D1Chart, sign_index: int) -> int:
    """Return the house number occupied by a sign in the chart."""
    for h in range(1, 13):
        if chart.houses[h].sign_index == sign_index:
            return h
    raise RuntimeError(f"Sign {sign_index} not found in any house")