"""Vimshottari Dasha engine — balance of first Mahadasha at birth.

The Vimshottari Dasha is a 120-year cycle divided among nine planets
in a fixed sequence. The Moon's birth nakshatra determines which
Mahadasha is active at birth, and the Moon's position within that
nakshatra determines how much of that Mahadasha remains.

This module implements the balance calculation only. The full
Mahadasha/Antardasha/Pratyantardasha tree is built in subsequent
sub-phases.

Reference: standard Parashari Vimshottari tables.
"""

from dataclasses import dataclass,field
from datetime import datetime, timedelta

from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import (
    NAKSHATRA_LORDS,
    NAKSHATRA_WIDTH,
    longitude_to_nakshatra,
)

from enum import Enum


class DashaLevel(str, Enum):
    """Level of a Dasha period in the hierarchy."""
    MAHADASHA = "mahadasha"
    ANTARDASHA = "antardasha"
    PRATYANTARDASHA = "pratyantardasha"


# Vimshottari Mahadasha years for each planet (total = 120 years)
VIMSHOTTARI_YEARS: dict[str, float] = {
    "Ketu": 7.0,
    "Venus": 20.0,
    "Sun": 6.0,
    "Moon": 10.0,
    "Mars": 7.0,
    "Rahu": 18.0,
    "Jupiter": 16.0,
    "Saturn": 19.0,
    "Mercury": 17.0,
}

# Vimshottari sequence order (the order in which Mahadashas proceed)
VIMSHOTTARI_SEQUENCE: tuple[str, ...] = (
    "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury",
)

# Dasha year length in days (Gregorian mean year, locked in Phase 0)
DASHA_YEAR_DAYS: float = 365.2425

@dataclass(frozen=True)
class TimelinePeriod:
    """A flat Dasha period for timeline visualization.

    level: the hierarchy level (mahadasha, antardasha, pratyantardasha).
    lord: the ruling planet.
    parent_lord: the parent period's lord (None for Mahadasha).
    grandparent_lord: the grandparent period's lord (None for Mahadasha/Antardasha).
    start_date, end_date, duration_years: as in other period types.
    is_balance: True if this is a balance period.
    """
    level: DashaLevel
    lord: Graha
    parent_lord: Graha | None
    grandparent_lord: Graha | None
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool


@dataclass(frozen=True)
class DashaBalance:
    """The balance of the first Mahadasha at birth.

    nakshatra_index: 0-based nakshatra index (0 = Ashwini).
    nakshatra_name: English nakshatra name.
    nakshatra_lord: the ruling planet (Graha enum).
    degree_in_nakshatra: degrees elapsed within the nakshatra (0 to 13.3333).
    fraction_elapsed: fraction of the nakshatra already traversed.
    fraction_remaining: fraction of the nakshatra remaining.
    mahadasha_total_years: total years of this planet's Mahadasha.
    balance_years: years of Mahadasha remaining at birth.
    balance_days: days of Mahadasha remaining at birth.
    """
    nakshatra_index: int
    nakshatra_name: str
    nakshatra_lord: Graha
    degree_in_nakshatra: float
    fraction_elapsed: float
    fraction_remaining: float
    mahadasha_total_years: float
    balance_years: float
    balance_days: float


@dataclass(frozen=True)
class MahadashaPeriod:
    """A single Mahadasha period.

    lord: the ruling planet.
    start_date: aware UTC datetime of period start.
    end_date: aware UTC datetime of period end.
    duration_years: total years for this period (may be less than
        the full Mahadasha for the first balance period).
    is_balance: True if this is the partial first Mahadasha at birth.
    """
    lord: Graha
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool

@dataclass(frozen=True)
class AntardashaPeriod:
    """A single Antardasha (sub-period) within a Mahadasha.

    lord: the ruling planet of this Antardasha.
    mahadasha_lord: the ruling planet of the parent Mahadasha.
    start_date: aware UTC datetime of period start.
    end_date: aware UTC datetime of period end.
    duration_years: duration in Vimshottari years.
    is_balance: True if this is the first partial Antardasha
        of a balance Mahadasha.
    """
    lord: Graha
    mahadasha_lord: Graha
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool

@dataclass(frozen=True)
class PratyantardashaPeriod:
    """A single Pratyantardasha (third-level) period.

    lord: the ruling planet of this Pratyantardasha.
    antardasha_lord: the ruling planet of the parent Antardasha.
    mahadasha_lord: the ruling planet of the parent Mahadasha.
    start_date: aware UTC datetime of period start.
    end_date: aware UTC datetime of period end.
    duration_years: duration in Vimshottari years.
    """
    lord: Graha
    antardasha_lord: Graha
    mahadasha_lord: Graha
    start_date: datetime
    end_date: datetime
    duration_years: float

@dataclass(frozen=True)
class DashaTree:
    """The complete Vimshottari Dasha tree for a profile.

    mahadashas: list of MahadashaPeriod, each with nested
        antardashas and pratyantardashas.
    """
    mahadashas: list[MahadashaPeriod]

@dataclass(frozen=True)
class MahadashaNode:
    """A Mahadasha with nested Antardasha nodes."""
    period: MahadashaPeriod
    antardashas: list["AntardashaNode"]


@dataclass(frozen=True)
class AntardashaNode:
    """An Antardasha with nested Pratyantardasha periods."""
    period: AntardashaPeriod
    pratyantardashas: list[PratyantardashaPeriod]


def build_pratyantardasha_sequence(
    antardasha: AntardashaPeriod,
) -> list[PratyantardashaPeriod]:
    """Build the Pratyantardasha sequence for a given Antardasha.

    The Pratyantardasha sequence follows the Vimshottari order
    starting from the Antardasha lord. Each Pratyantardasha's
    duration is proportional to the planet's Vimshottari years
    relative to 120.

    Args:
        antardasha: the parent AntardashaPeriod.

    Returns:
        List of nine PratyantardashaPeriod, in chronological order.
    """
    antardasha_lord_name = _name_from_graha(antardasha.lord)
    sequence = _sequence_from(antardasha_lord_name)

    periods: list[PratyantardashaPeriod] = []
    current_start = antardasha.start_date

    for lord_name in sequence:
        years = antardasha.duration_years * (
            VIMSHOTTARI_YEARS[lord_name] / 120.0
        )
        days = years * DASHA_YEAR_DAYS
        end = current_start + timedelta(days=days)

        periods.append(PratyantardashaPeriod(
            lord=_graha_from_name(lord_name),
            antardasha_lord=antardasha.lord,
            mahadasha_lord=antardasha.mahadasha_lord,
            start_date=current_start,
            end_date=end,
            duration_years=years,
        ))
        current_start = end

    return periods


def build_all_pratyantardashas(
    antardashas: list[AntardashaPeriod],
) -> dict[Graha, list[PratyantardashaPeriod]]:
    """Build Pratyantardasha sequences for all Antardashas.

    Returns a dict mapping the Antardasha lord to its Pratyantardasha
    list. If an Antardasha lord appears multiple times (due to cycles),
    the dict stores only the last one. For full timeline queries, use
    the list-of-periods approach.
    """
    result: dict[Graha, list[PratyantardashaPeriod]] = {}
    for ad in antardashas:
        result[ad.lord] = build_pratyantardasha_sequence(ad)
    return result


def _sequence_from(start_name: str) -> list[str]:
    """Return the Vimshottari sequence starting from a given planet.

    Example: _sequence_from("Mars") -> ["Mars", "Rahu", "Jupiter",
        "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon"]
    """
    start_idx = VIMSHOTTARI_SEQUENCE.index(start_name)
    return list(VIMSHOTTARI_SEQUENCE[start_idx:]) + list(
        VIMSHOTTARI_SEQUENCE[:start_idx]
    )


def build_antardasha_sequence(
    mahadasha: MahadashaPeriod,
) -> list[AntardashaPeriod]:
    """Build the Antardasha sequence for a given Mahadasha.

    The Antardasha sequence follows the Vimshottari order starting
    from the Mahadasha lord. Each Antardasha's duration is
    proportional to the planet's Vimshottari years relative to 120.

    Args:
        mahadasha: the parent MahadashaPeriod.

    Returns:
        List of nine AntardashaPeriod, in chronological order.
    """
    mahadasha_lord_name = _name_from_graha(mahadasha.lord)
    sequence = _sequence_from(mahadasha_lord_name)

    periods: list[AntardashaPeriod] = []
    current_start = mahadasha.start_date

    for i, lord_name in enumerate(sequence):
        years = mahadasha.duration_years * (
            VIMSHOTTARI_YEARS[lord_name] / 120.0
        )
        days = years * DASHA_YEAR_DAYS
        end = current_start + timedelta(days=days)

        periods.append(AntardashaPeriod(
            lord=_graha_from_name(lord_name),
            mahadasha_lord=mahadasha.lord,
            start_date=current_start,
            end_date=end,
            duration_years=years,
            is_balance=(i == 0 and mahadasha.is_balance),
        ))
        current_start = end

    return periods


def build_all_antardashas(
    mahadashas: list[MahadashaPeriod],
) -> dict[Graha, list[AntardashaPeriod]]:
    """Build Antardasha sequences for all Mahadashas.

    Returns a dict mapping the Mahadasha lord to its Antardasha list.
    Note: if a planet appears in multiple Mahadashas (due to cycles),
    the dict will only store the last one. Use the list-of-periods
    approach for full timeline queries.
    """
    result: dict[Graha, list[AntardashaPeriod]] = {}
    for md in mahadashas:
        result[md.lord] = build_antardasha_sequence(md)
    return result

def _graha_from_name(name: str) -> Graha:
    """Map a nakshatra lord name to a Graha enum."""
    mapping = {
        "Ketu": Graha.KETU,
        "Venus": Graha.VENUS,
        "Sun": Graha.SUN,
        "Moon": Graha.MOON,
        "Mars": Graha.MARS,
        "Rahu": Graha.RAHU,
        "Jupiter": Graha.JUPITER,
        "Saturn": Graha.SATURN,
        "Mercury": Graha.MERCURY,
    }
    if name not in mapping:
        raise ValueError(f"Unknown nakshatra lord: {name!r}")
    return mapping[name]

def _next_in_sequence(current: str) -> str:
    """Return the next planet in the Vimshottari sequence."""
    idx = VIMSHOTTARI_SEQUENCE.index(current)
    return VIMSHOTTARI_SEQUENCE[(idx + 1) % len(VIMSHOTTARI_SEQUENCE)]

def _name_from_graha(graha: Graha) -> str:
    """Reverse map a Graha enum to its Vimshottari name."""
    reverse = {
        Graha.KETU: "Ketu",
        Graha.VENUS: "Venus",
        Graha.SUN: "Sun",
        Graha.MOON: "Moon",
        Graha.MARS: "Mars",
        Graha.RAHU: "Rahu",
        Graha.JUPITER: "Jupiter",
        Graha.SATURN: "Saturn",
        Graha.MERCURY: "Mercury",
    }
    return reverse[graha]

def build_mahadasha_sequence(
    birth_datetime: datetime,
    balance: DashaBalance,
    cycles: int = 1,
) -> list[MahadashaPeriod]:
    """Build the full Mahadasha sequence from birth.

    Args:
        birth_datetime: aware UTC datetime of birth.
        balance: DashaBalance from calculate_balance().
        cycles: number of full 120-year cycles to generate after
            the initial balance period. Default 1.

    Returns:
        List of MahadashaPeriod, in chronological order.
    """
    periods: list[MahadashaPeriod] = []

    # First period: the balance Mahadasha at birth
    current_lord_name = _name_from_graha(balance.nakshatra_lord)
    current_start = birth_datetime
    current_duration_days = balance.balance_days
    current_end = current_start + timedelta(days=current_duration_days)
    periods.append(MahadashaPeriod(
        lord=balance.nakshatra_lord,
        start_date=current_start,
        end_date=current_end,
        duration_years=balance.balance_years,
        is_balance=True,
    ))

    # Subsequent periods: full Mahadashas in sequence order
    total_full_periods = cycles * len(VIMSHOTTARI_SEQUENCE)
    for _ in range(total_full_periods):
        current_lord_name = _next_in_sequence(current_lord_name)
        total_years = VIMSHOTTARI_YEARS[current_lord_name]
        duration_days = total_years * DASHA_YEAR_DAYS

        start = current_end
        end = start + timedelta(days=duration_days)
        periods.append(MahadashaPeriod(
            lord=_graha_from_name(current_lord_name),
            start_date=start,
            end_date=end,
            duration_years=total_years,
            is_balance=False,
        ))
        current_end = end

    return periods


def calculate_balance(moon_longitude: float) -> DashaBalance:
    """Calculate the balance of the first Mahadasha at birth.

    Args:
        moon_longitude: the Moon's sidereal longitude (0-360°).

    Returns:
        DashaBalance with the nakshatra, lord, fraction, and
        remaining years/days.
    """
    nak = longitude_to_nakshatra(moon_longitude)

    # Degree elapsed within the nakshatra
    degree_in_nak = nak.degree_in_nakshatra
    fraction_elapsed = degree_in_nak / NAKSHATRA_WIDTH
    fraction_remaining = 1.0 - fraction_elapsed

    lord_name = NAKSHATRA_LORDS[nak.nakshatra_index]
    lord = _graha_from_name(lord_name)
    total_years = VIMSHOTTARI_YEARS[lord_name]

    balance_years = fraction_remaining * total_years
    balance_days = balance_years * DASHA_YEAR_DAYS

    return DashaBalance(
        nakshatra_index=nak.nakshatra_index,
        nakshatra_name=nak.nakshatra_name,
        nakshatra_lord=lord,
        degree_in_nakshatra=degree_in_nak,
        fraction_elapsed=fraction_elapsed,
        fraction_remaining=fraction_remaining,
        mahadasha_total_years=total_years,
        balance_years=balance_years,
        balance_days=balance_days,
    )

def build_dasha_tree(
    birth_datetime: datetime,
    moon_longitude: float,
    cycles: int = 1,
) -> list[MahadashaNode]:
    """Build the complete Dasha tree from birth.

    Args:
        birth_datetime: aware UTC datetime of birth.
        moon_longitude: the Moon's sidereal longitude (0-360°).
        cycles: number of full 120-year cycles after the initial
            balance period. Default 1.

    Returns:
        List of MahadashaNode, each with nested AntardashaNode and
        PratyantardashaPeriod lists.
    """
    balance = calculate_balance(moon_longitude)
    mahadashas = build_mahadasha_sequence(birth_datetime, balance, cycles)

    tree: list[MahadashaNode] = []
    for md in mahadashas:
        antardashas = build_antardasha_sequence(md)
        ad_nodes: list[AntardashaNode] = []
        for ad in antardashas:
            pds = build_pratyantardasha_sequence(ad)
            ad_nodes.append(AntardashaNode(period=ad, pratyantardashas=pds))
        tree.append(MahadashaNode(period=md, antardashas=ad_nodes))

    return tree

@dataclass(frozen=True)
class ActiveDasha:
    """The active Mahadasha, Antardasha, and Pratyantardasha at a moment.

    mahadasha: the active MahadashaPeriod.
    antardasha: the active AntardashaPeriod.
    pratyantardasha: the active PratyantardashaPeriod.
    """
    mahadasha: MahadashaPeriod
    antardasha: AntardashaPeriod
    pratyantardasha: PratyantardashaPeriod


def find_active_dasha_at(
    tree: list[MahadashaNode],
    target: datetime,
) -> ActiveDasha | None:
    """Find the active Mahadasha, Antardasha, and Pratyantardasha at a datetime.

    Returns None if the target is outside the range of the tree.

    Boundary convention: [start, end). A target exactly at start_date
    belongs to that period. A target exactly at end_date belongs to
    the next period.
    """
    for md_node in tree:
        md = md_node.period
        if not (md.start_date <= target < md.end_date):
            continue

        for ad_node in md_node.antardashas:
            ad = ad_node.period
            if not (ad.start_date <= target < ad.end_date):
                continue

            for pd in ad_node.pratyantardashas:
                if pd.start_date <= target < pd.end_date:
                    return ActiveDasha(
                        mahadasha=md,
                        antardasha=ad,
                        pratyantardasha=pd,
                    )

    return None


def find_mahadasha_at(
    tree: list[MahadashaNode],
    target: datetime,
) -> MahadashaPeriod | None:
    """Find the active Mahadasha at a datetime. Simpler than the full tree."""
    for md_node in tree:
        md = md_node.period
        if md.start_date <= target < md.end_date:
            return md
    return None

def flatten_dasha_tree(
    tree: list[MahadashaNode],
    level: DashaLevel | None = None,
) -> list[TimelinePeriod]:
    """Flatten the nested Dasha tree into a chronological list.

    Args:
        tree: the nested Dasha tree from build_dasha_tree().
        level: if provided, filter to only that level. None returns
            all levels (Mahadasha, Antardasha, Pratyantardasha).

    Returns:
        Flat list of TimelinePeriod, sorted chronologically by
        start_date.
    """
    periods: list[TimelinePeriod] = []

    for md_node in tree:
        md = md_node.period
        if level is None or level == DashaLevel.MAHADASHA:
            periods.append(TimelinePeriod(
                level=DashaLevel.MAHADASHA,
                lord=md.lord,
                parent_lord=None,
                grandparent_lord=None,
                start_date=md.start_date,
                end_date=md.end_date,
                duration_years=md.duration_years,
                is_balance=md.is_balance,
            ))

        for ad_node in md_node.antardashas:
            ad = ad_node.period
            if level is None or level == DashaLevel.ANTARDASHA:
                periods.append(TimelinePeriod(
                    level=DashaLevel.ANTARDASHA,
                    lord=ad.lord,
                    parent_lord=md.lord,
                    grandparent_lord=None,
                    start_date=ad.start_date,
                    end_date=ad.end_date,
                    duration_years=ad.duration_years,
                    is_balance=ad.is_balance,
                ))

            if level is None or level == DashaLevel.PRATYANTARDASHA:
                for pd in ad_node.pratyantardashas:
                    periods.append(TimelinePeriod(
                        level=DashaLevel.PRATYANTARDASHA,
                        lord=pd.lord,
                        parent_lord=ad.lord,
                        grandparent_lord=md.lord,
                        start_date=pd.start_date,
                        end_date=pd.end_date,
                        duration_years=pd.duration_years,
                        is_balance=False,
                    ))

    # Sort chronologically by start_date, then by level
    # (Mahadasha before Antardasha before Pratyantardasha)
    level_order = {
        DashaLevel.MAHADASHA: 0,
        DashaLevel.ANTARDASHA: 1,
        DashaLevel.PRATYANTARDASHA: 2,
    }
    periods.sort(key=lambda p: (p.start_date, level_order[p.level]))
    return periods