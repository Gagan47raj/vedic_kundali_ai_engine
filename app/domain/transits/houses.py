"""Transit through houses: map transit signs to natal houses.

Uses the natal Ascendant sign as House 1 (Whole Sign). For each
graha, determine:
- the natal house (from the birth chart)
- the transit house (at the target datetime)
- the transit sign and its lord
- the lord of the transit house (the sign occupying that house)

This is the core transit question: "Which house is Jupiter
transiting for this person?"
"""

from dataclasses import dataclass
from datetime import datetime

from app.domain.charts.d1 import house_for_sign
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.positions import transit_positions_at
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


@dataclass(frozen=True)
class TransitHouseReport:
    """House comparison for one graha.

    graha: the planet.
    natal_house: 1-based house in the natal chart.
    natal_sign_index: 0-based sign index at birth.
    transit_house: 1-based house the graha is transiting.
    transit_sign_index: 0-based sign index at target datetime.
    transit_sign_name: English sign name at target datetime.
    transit_sign_lord: the ruling planet of the transit sign.
    house_lord: the ruling planet of the house being transited.
    """
    graha: Graha
    natal_house: int
    natal_sign_index: int
    transit_house: int
    transit_sign_index: int
    transit_sign_name: str
    transit_sign_lord: str
    house_lord: str


def transit_houses_at(
    natal_positions: dict[Graha, PlanetPosition],
    natal_ascendant_sign_index: int,
    target_datetime: datetime,
    config: AstrologyConfig | None = None,
) -> list[TransitHouseReport]:
    """Compare natal and transit houses for all nine grahas.

    Args:
        natal_positions: dict of Graha -> PlanetPosition from birth.
        natal_ascendant_sign_index: 0-based sign index of the natal Ascendant.
        target_datetime: aware UTC datetime of the transit moment.
        config: convention bundle. If None, uses the project default.

    Returns:
        List of TransitHouseReport, one per graha, in Graha enum order.
    """
    transit_positions = transit_positions_at(target_datetime, config)

    reports: list[TransitHouseReport] = []
    for graha in Graha:
        natal = natal_positions[graha]
        transit = transit_positions[graha]

        natal_sign = longitude_to_sign(natal.longitude)
        transit_sign = longitude_to_sign(transit.longitude)

        natal_house = house_for_sign(
            natal_sign.sign_index, natal_ascendant_sign_index
        )
        transit_house = house_for_sign(
            transit_sign.sign_index, natal_ascendant_sign_index
        )

        # The house lord is the lord of the sign occupying that house.
        # In Whole Sign, the house's sign is:
        house_sign_index = (natal_ascendant_sign_index + transit_house - 1) % 12
        house_lord = SIGN_LORDS[house_sign_index]

        reports.append(TransitHouseReport(
            graha=graha,
            natal_house=natal_house,
            natal_sign_index=natal_sign.sign_index,
            transit_house=transit_house,
            transit_sign_index=transit_sign.sign_index,
            transit_sign_name=transit_sign.sign_name,
            transit_sign_lord=SIGN_LORDS[transit_sign.sign_index],
            house_lord=house_lord,
        ))

    return reports