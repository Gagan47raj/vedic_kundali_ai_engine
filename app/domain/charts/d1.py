"""D1 (Rashi) chart engine — Whole Sign house mapping.

The D1 chart is the primary birth chart. This module builds it
incrementally. Phase 4.2 implements house mapping only: which house
each graha occupies, given the Ascendant sign and Whole Sign houses.

Later phases extend this module:
- 4.3: planet-to-sign assignment (already have sign from Phase 4.1)
- 4.4: house lords
- 4.5: conjunctions
- 4.6: aspects
- 4.7: dignity
- 4.10: combustion
- 4.12: standardized D1 JSON

Phase 4.2 deliberately does not compute house cusps or degrees.
Whole Sign houses are defined by sign only.
"""

from dataclasses import dataclass

from app.domain.veda.dignity import classify_dignity
from app.domain.veda.sign import (
    SIGN_NAMES,
    SignPlacement,
    longitude_to_sign,
)

from app.domain.charts.types import (
    AscendantInfo,
    D1Chart,
    HouseInfo,
    PlanetInChart,
    SignInfo,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.nakshatra import longitude_to_nakshatra
from app.domain.veda.sign import SIGN_LORDS, SIGN_NAMES, longitude_to_sign
from app.domain.charts.conjunctions import detect_conjunctions
from app.domain.charts.aspects import compute_aspects
from app.domain.veda.combustion import classify_combustion



@dataclass(frozen=True)
class HousePlacement:
    """A graha's or the Ascendant's house assignment.

    house_number: 1-based (1 through 12).
    sign_index: 0-based zodiac sign index of the occupied sign.
    sign_name: English sign name.
    degree_in_sign: degrees within the sign (informational).
    longitude: the input sidereal longitude.
    """

    house_number: int
    sign_index: int
    sign_name: str
    degree_in_sign: float
    longitude: float


def house_for_sign(sign_index: int, ascendant_sign_index: int) -> int:
    """Return the Whole Sign house number (1-12) for a sign.

    House 1 is the Ascendant's sign. Houses proceed zodiacally.
    """
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign_index must be 0-11, got {sign_index}")
    if not 0 <= ascendant_sign_index <= 11:
        raise ValueError(
            f"ascendant_sign_index must be 0-11, got {ascendant_sign_index}"
        )
    return ((sign_index - ascendant_sign_index) % 12) + 1


def house_placement(
    longitude: float, ascendant_sign_index: int
) -> HousePlacement:
    """Map a sidereal longitude to its Whole Sign house placement.

    Uses Phase 4.1's longitude_to_sign() for sign mapping, then
    computes the house number relative to the Ascendant sign.
    """
    sign: SignPlacement = longitude_to_sign(longitude)
    house = house_for_sign(sign.sign_index, ascendant_sign_index)
    return HousePlacement(
        house_number=house,
        sign_index=sign.sign_index,
        sign_name=sign.sign_name,
        degree_in_sign=sign.degree_in_sign,
        longitude=sign.longitude,
    )


def house_sign_table(ascendant_sign_index: int) -> dict[int, int]:
    """Return a mapping of house number -> sign index.

    Useful for the frontend and for validating that all 12 houses
    are assigned exactly once.
    """
    if not 0 <= ascendant_sign_index <= 11:
        raise ValueError(
            f"ascendant_sign_index must be 0-11, got {ascendant_sign_index}"
        )
    return {
        house: (ascendant_sign_index + house - 1) % 12
        for house in range(1, 13)
    }

def build_d1_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
    retrogrades: dict[Graha, bool],
) -> D1Chart:
    """Assemble the complete D1 chart from Phase 3 output.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.
        retrogrades: dict of retrograde status from Phase 3.10.

    Returns:
        A D1Chart with planets, houses, and signs views.
    """
    asc_sign = longitude_to_sign(ascendant.longitude)
    asc_info = AscendantInfo(
        longitude=ascendant.longitude,
        sign_index=asc_sign.sign_index,
        sign_name=asc_sign.sign_name,
        degree_in_sign=asc_sign.degree_in_sign,
    )

    # Build per-graha placements
    planets: dict[Graha, PlanetInChart] = {}
    house_planets: dict[int, list[Graha]] = {h: [] for h in range(1, 13)}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        sign = longitude_to_sign(pos.longitude)
        house_num = house_for_sign(sign.sign_index, asc_sign.sign_index)
        nak = longitude_to_nakshatra(pos.longitude)

        if Graha.SUN not in positions:
            raise ValueError("positions must include Graha.SUN for combustion calculation")
        
        sun_longitude = positions[Graha.SUN].longitude

        planets[graha] = PlanetInChart(
            graha=graha,
            longitude=pos.longitude,
            sign_index=sign.sign_index,
            sign_name=sign.sign_name,
            degree_in_sign=sign.degree_in_sign,
            house_number=house_num,
            nakshatra_name=nak.nakshatra_name,
            pada=nak.pada,
            is_retrograde=retrogrades[graha],
            dignity=classify_dignity(graha, sign.sign_index, sign.degree_in_sign),
            combustion=classify_combustion(
                graha, pos.longitude, sun_longitude, retrogrades[graha]
            ),
        )
        
        house_planets[house_num].append(graha)
        sign_planets[sign.sign_index].append(graha) 

    # Build house and sign views
    houses: dict[int, HouseInfo] = {}
    signs: dict[int, SignInfo] = {}
    for h in range(1, 13):
        sign_idx = (asc_sign.sign_index + h - 1) % 12
        houses[h] = HouseInfo(
            house_number=h,
            sign_index=sign_idx,
            sign_name=SIGN_NAMES[sign_idx],
            planets=tuple(sorted(house_planets[h], key=lambda g: g.value)),
            house_lord=SIGN_LORDS[sign_idx],
        )
    for s in range(12):
        signs[s] = SignInfo(
            sign_index=s,
            sign_name=SIGN_NAMES[s],
            planets=tuple(sorted(sign_planets[s], key=lambda g: g.value)),
        )

    chart = D1Chart(
        ascendant=asc_info,
        planets=planets,
        houses=houses,
        signs=signs,
    )

    from dataclasses import replace

    chart = replace(chart, conjunctions=detect_conjunctions(chart))
    chart = replace(chart, aspects=compute_aspects(chart))
    return chart