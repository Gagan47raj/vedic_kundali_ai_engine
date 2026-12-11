"""Transit conjunctions over natal planets.

A transit conjunction occurs when a transit graha occupies the same
sign as a natal graha. In Whole Sign, this is sign-based, not
degree-based. Self-conjunctions are excluded.
"""

from dataclasses import dataclass
from datetime import datetime

from app.domain.charts.d1 import house_for_sign
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.positions import transit_positions_at
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


@dataclass(frozen=True)
class TransitConjunctionReport:
    """A transit conjunction over a natal planet.

    transit_graha: the transiting planet.
    natal_graha: the natal planet being transited over.
    sign_index: 0-based sign index where the conjunction occurs.
    sign_name: English sign name.
    house_number: the natal house this sign occupies.
    transit_sign_lord: the ruling planet of the sign.
    """
    transit_graha: Graha
    natal_graha: Graha
    sign_index: int
    sign_name: str
    house_number: int
    transit_sign_lord: str


def transit_conjunctions_at(
    natal_positions: dict[Graha, PlanetPosition],
    natal_ascendant_sign_index: int,
    target_datetime: datetime,
    config: AstrologyConfig | None = None,
) -> list[TransitConjunctionReport]:
    """Find all transit conjunctions over natal planets.

    A conjunction is defined as same sign (Whole Sign). Self-conjunctions
    (transit Sun over natal Sun, etc.) are excluded.

    Args:
        natal_positions: dict of Graha -> PlanetPosition from birth.
        natal_ascendant_sign_index: 0-based sign index of the natal Ascendant.
        target_datetime: aware UTC datetime of the transit moment.
        config: convention bundle. If None, uses the project default.

    Returns:
        List of TransitConjunctionReport, one per conjunction.
        Ordered by transit graha enum value, then natal graha enum value.
    """
    transit_positions = transit_positions_at(target_datetime, config)

    # Map natal graha -> natal sign
    natal_signs: dict[Graha, int] = {}
    for graha, pos in natal_positions.items():
        natal_signs[graha] = longitude_to_sign(pos.longitude).sign_index

    reports: list[TransitConjunctionReport] = []
    for transit_graha in Graha:
        transit_sign = longitude_to_sign(
            transit_positions[transit_graha].longitude
        ).sign_index

        for natal_graha in Graha:
            if transit_graha == natal_graha:
                continue
            if natal_signs[natal_graha] != transit_sign:
                continue

            # Found a conjunction
            house = house_for_sign(transit_sign, natal_ascendant_sign_index)
            reports.append(TransitConjunctionReport(
                transit_graha=transit_graha,
                natal_graha=natal_graha,
                sign_index=transit_sign,
                sign_name=longitude_to_sign(
                    transit_positions[transit_graha].longitude
                ).sign_name,
                house_number=house,
                transit_sign_lord=SIGN_LORDS[transit_sign],
            ))

    return reports