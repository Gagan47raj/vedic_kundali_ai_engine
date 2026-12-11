"""Vara — weekday, ruled by a planet.

The seven weekdays are ruled by:
Sunday (Sun), Monday (Moon), Tuesday (Mars), Wednesday (Mercury),
Thursday (Jupiter), Friday (Venus), Saturday (Saturn).
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class VaraResult:
    """Vara (weekday) calculation result.

    vara_number: 0 = Sunday, 1 = Monday, ..., 6 = Saturday.
    vara_name: English weekday name.
    ruling_planet: the planet that rules the weekday.
    """
    vara_number: int
    vara_name: str
    ruling_planet: str


VARA_NAMES: tuple[str, ...] = (
    "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday",
)

VARA_RULERS: tuple[str, ...] = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
)


def compute_vara(dt: datetime) -> VaraResult:
    """Compute Vara from a datetime.

    Args:
        dt: the datetime (UTC, but only the day matters).

    Returns:
        VaraResult with weekday number, name, and ruling planet.
    """
    # Python's weekday(): Monday=0, Sunday=6
    # Convert to Vedic: Sunday=0, Monday=1, ..., Saturday=6
    python_weekday = dt.weekday()
    vara_number = (python_weekday + 1) % 7

    return VaraResult(
        vara_number=vara_number,
        vara_name=VARA_NAMES[vara_number],
        ruling_planet=VARA_RULERS[vara_number],
    )