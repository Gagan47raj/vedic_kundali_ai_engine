"""Sign ingress tracking for transit planets.

Detects when a planet crosses a sign boundary within a date range.
Each ingress is recorded with its direction (direct or retrograde).

Sampling-based detection: the planet's sign is sampled at regular
intervals, and a change is detected when the sign differs from the
previous sample. The ingress date is reported at the sample where
the change is detected, not interpolated.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha
from app.domain.transits.positions import transit_positions_at
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


@dataclass(frozen=True)
class IngressReport:
    """A sign ingress for a planet.

    graha: the planet.
    ingress_date: when the ingress was detected (approximate to
        the sampling interval).
    from_sign_index: 0-based sign index the planet left.
    from_sign_name: English sign name the planet left.
    to_sign_index: 0-based sign index the planet entered.
    to_sign_name: English sign name the planet entered.
    direction: "direct" (zodiacal forward) or "retrograde"
        (zodiacal backward).
    """
    graha: Graha
    ingress_date: datetime
    from_sign_index: int
    from_sign_name: str
    to_sign_index: int
    to_sign_name: str
    direction: str


def _sign_of(graha: Graha, dt: datetime, config: AstrologyConfig | None) -> int:
    positions = transit_positions_at(dt, config)
    return longitude_to_sign(positions[graha].longitude).sign_index


def find_ingresses_in_range(
    graha: Graha,
    start_date: datetime,
    end_date: datetime,
    sample_days: int = 1,
    config: AstrologyConfig | None = None,
    include_moon: bool = False,
) -> list[IngressReport]:
    """Find all sign ingresses for a graha within a date range.

    Args:
        graha: the planet to track.
        start_date: aware UTC datetime of range start.
        end_date: aware UTC datetime of range end.
        sample_days: sampling interval in days. Default 1.
        config: convention bundle.
        include_moon: if False, Moon is excluded (it changes sign
            every ~2.5 days, producing ~146 ingresses/year). Default
            False for a manageable result.

    Returns:
        List of IngressReport, sorted chronologically.
    """
    if graha == Graha.MOON and not include_moon:
        return []

    reports: list[IngressReport] = []
    prev_sign = _sign_of(graha, start_date, config)
    current = start_date + timedelta(days=sample_days)

    while current <= end_date:
        current_sign = _sign_of(graha, current, config)

        if current_sign != prev_sign:
            # Determine direction: forward (direct) or backward (retrograde)
            diff = (current_sign - prev_sign) % 12
            if diff <= 6:
                direction = "direct"
            else:
                direction = "retrograde"

            reports.append(IngressReport(
                graha=graha,
                ingress_date=current,
                from_sign_index=prev_sign,
                from_sign_name=SIGN_NAMES[prev_sign],
                to_sign_index=current_sign,
                to_sign_name=SIGN_NAMES[current_sign],
                direction=direction,
            ))
            prev_sign = current_sign

        current += timedelta(days=sample_days)

    return reports


def find_all_ingresses_in_range(
    start_date: datetime,
    end_date: datetime,
    sample_days: int = 1,
    config: AstrologyConfig | None = None,
) -> list[IngressReport]:
    """Find all ingresses for all planets (excluding Moon by default).

    Sun, Mercury, Venus, Mars, Jupiter, Saturn, Rahu, Ketu.
    """
    all_ingresses: list[IngressReport] = []
    for graha in Graha:
        if graha == Graha.MOON:
            continue
        ingresses = find_ingresses_in_range(
            graha, start_date, end_date, sample_days, config
        )
        all_ingresses.extend(ingresses)
    all_ingresses.sort(key=lambda i: (i.ingress_date, i.graha.value))
    return all_ingresses