"""Transit through signs: compare natal vs transit sign for each graha.

For each of the nine grahas, determine:
- the natal sign (from the profile's birth chart)
- the transit sign (at the target datetime)
- whether they are the same, opposite, or different
- the transit sign's lord

This is the first step toward house transits. House transits
require the natal Ascendant to map transit signs to houses.
"""

from dataclasses import dataclass
from datetime import datetime

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.positions import transit_positions_at
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


@dataclass(frozen=True)
class TransitSignReport:
    """Sign comparison for one graha.

    graha: the planet.
    natal_sign_index: 0-based sign index at birth.
    natal_sign_name: English sign name at birth.
    transit_sign_index: 0-based sign index at target datetime.
    transit_sign_name: English sign name at target datetime.
    transit_sign_lord: the ruling planet of the transit sign.
    is_same_sign: True if natal and transit are the same sign.
    is_opposite_sign: True if transit is 180° from natal (7th sign).
    """
    graha: Graha
    natal_sign_index: int
    natal_sign_name: str
    transit_sign_index: int
    transit_sign_name: str
    transit_sign_lord: str
    is_same_sign: bool
    is_opposite_sign: bool


def transit_signs_at(
    natal_positions: dict[Graha, PlanetPosition],
    target_datetime: datetime,
    config: AstrologyConfig | None = None,
) -> list[TransitSignReport]:
    """Compare natal and transit signs for all nine grahas.

    Args:
        natal_positions: dict of Graha -> PlanetPosition from the
            birth chart.
        target_datetime: aware UTC datetime of the transit moment.
        config: convention bundle. If None, uses the project default.

    Returns:
        List of TransitSignReport, one per graha, in Graha enum order.
    """
    transit_positions = transit_positions_at(target_datetime, config)

    reports: list[TransitSignReport] = []
    for graha in Graha:
        natal = natal_positions[graha]
        transit = transit_positions[graha]

        natal_sign = longitude_to_sign(natal.longitude)
        transit_sign = longitude_to_sign(transit.longitude)

        is_same = natal_sign.sign_index == transit_sign.sign_index
        is_opposite = (
            (natal_sign.sign_index - transit_sign.sign_index) % 12 == 6
        )

        reports.append(TransitSignReport(
            graha=graha,
            natal_sign_index=natal_sign.sign_index,
            natal_sign_name=natal_sign.sign_name,
            transit_sign_index=transit_sign.sign_index,
            transit_sign_name=transit_sign.sign_name,
            transit_sign_lord=SIGN_LORDS[transit_sign.sign_index],
            is_same_sign=is_same,
            is_opposite_sign=is_opposite,
        ))

    return reports