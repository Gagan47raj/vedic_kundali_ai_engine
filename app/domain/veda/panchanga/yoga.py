"""Yoga — based on the sum of Sun and Moon longitudes.

27 Yogas of 13°20' each.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class YogaResult:
    """Yoga calculation result.

    yoga_number: 1-27.
    yoga_name: the Yoga name.
    fraction_elapsed: fraction of the Yoga elapsed (0-1).
    """
    yoga_number: int
    yoga_name: str
    fraction_elapsed: float


# 27 Yoga names
YOGA_NAMES: tuple[str, ...] = (
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana",
    "Atiganda", "Sukarma", "Dhriti", "Shula", "Ganda",
    "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma",
    "Indra", "Vaidhriti",
)


def compute_yoga(
    sun_longitude: float,
    moon_longitude: float,
) -> YogaResult:
    """Compute Yoga from Sun and Moon longitudes."""
    total = (sun_longitude + moon_longitude) % 360.0
    yoga_width = 360.0 / 27.0
    yoga_number = int(total / yoga_width) + 1
    fraction_elapsed = (total % yoga_width) / yoga_width

    return YogaResult(
        yoga_number=yoga_number,
        yoga_name=YOGA_NAMES[yoga_number - 1],
        fraction_elapsed=fraction_elapsed,
    )