
from pathlib import Path
import os
import math
from datetime import UTC, datetime
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, NodeType, Planet, PlanetPosition

import swisseph as swe
import warnings


from app.domain.ephemeris.types import Planet, PlanetPosition

def configure_ephemeris_path(path: str | Path) -> None:
    os.environ.pop("SE_EPHE_PATH", None)

    ephe_dir = Path(path).expanduser().resolve()

    required_files = ("sepl_18.se1", "semo_18.se1")

    if not ephe_dir.is_dir():
        raise RuntimeError(
            f"Ephemeris directory does not exist: {ephe_dir}"
        )

    missing = [
        filename
        for filename in required_files
        if not (ephe_dir / filename).is_file()
    ]

    if missing:
        raise RuntimeError(
            f"Missing Swiss Ephemeris files in {ephe_dir}: {missing}"
        )

    swe.set_ephe_path(str(ephe_dir))

    print(f"Swiss Ephemeris configured: {ephe_dir}")




# ---------------------------------------------------------------------------
# Julian Day
# ---------------------------------------------------------------------------


def julian_day(
    year: int,
    month: int,
    day: int,
    hour_ut: float,
) -> float:
    """Convert a UTC calendar date and decimal hour to Julian Day.

    hour_ut: decimal hours in UTC (e.g., 18.5 for 18:30 UTC).
    Uses the Gregorian calendar.
    """
    return swe.julday(year, month, day, hour_ut, swe.GREG_CAL)


# ---------------------------------------------------------------------------
# Planetary positions
# ---------------------------------------------------------------------------



def calc_planet_position(
    jd_ut: float,
    planet: Planet,
    flags: int,
) -> PlanetPosition:
    """Calculate a planet's position at the given Julian Day (UT)."""
    print("DEBUG Swiss module:", swe.__file__)
    print("DEBUG ephemeris path env:", os.environ.get("SE_EPHE_PATH"))
    print("DEBUG calculation flags:", flags)
    
    result = swe.calc_ut(jd_ut, int(planet), flags)

    # pysweph 2.10.3.6:
    # (values, returned_flags, error_string)

    if (
        isinstance(result, tuple)
        and len(result) == 3
        and isinstance(result[0], (tuple, list))
    ):
        values, returned_flags, error = result

        if error:
            warnings.warn(
                f"Swiss Ephemeris warning for {planet.name}: {error}",
                RuntimeWarning,
                stacklevel=2,
            )

    # Older return formats
    elif (
        isinstance(result, tuple)
        and len(result) == 2
        and isinstance(result[0], (tuple, list))
    ):
        values, metadata = result

        if isinstance(metadata, str) and metadata:
            warnings.warn(
                f"Swiss Ephemeris warning for {planet.name}: {metadata}",
                RuntimeWarning,
                stacklevel=2,
            )

    else:
        values = result

    if not isinstance(values, (tuple, list)) or len(values) < 3:
        raise RuntimeError(
            f"Invalid planetary position for {planet.name}: {values}"
        )

    if flags & swe.FLG_SPEED and len(values) < 6:
        raise RuntimeError(
            f"Missing speed data for {planet.name}: {values}"
        )

    return PlanetPosition(
        longitude=float(values[0]),
        latitude=float(values[1]),
        distance=float(values[2]),
        speed_longitude=float(values[3]) if len(values) > 3 else 0.0,
    )




# ---------------------------------------------------------------------------
# Houses
# ---------------------------------------------------------------------------


def calculate_houses(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: bytes,
) -> tuple[list[float], list[float]]:
    """Calculate house cusps and angles.

    Returns (cusps, ascmc) where:
    - cusps: list of 12 floats, index 0 = 1st house cusp (0-360°).
      The raw pysweph tuple has an empty index 0; this function strips it.
    - ascmc: list of 8 floats, ascmc[0] = Ascendant, ascmc[1] = Midheaven.

    house_system: single-byte code, e.g., b'P' for Placidus, b'W' for Whole Sign.
    """
    raw_cusps, ascmc = swe.houses(jd_ut, latitude, longitude, house_system)

    # pysweph 2.10.3.4+: raw_cusps has 13 elements, index 0 empty.
    # pyswisseph legacy: 12 elements, index 0 = 1st cusp.
    # Detect by length and normalize to 12 cusps with index 0 = 1st house.
    if len(raw_cusps) >= 13:
        cusps = list(raw_cusps[1:13])
    elif len(raw_cusps) == 12:
        cusps = list(raw_cusps)
    else:
        raise RuntimeError(
            f"Unexpected house cusp tuple length: {len(raw_cusps)}. "
            "Expected 12 (pyswisseph) or 13 (pysweph)."
        )

    return cusps, list(ascmc)


# ---------------------------------------------------------------------------
# Ayanamsa
# ---------------------------------------------------------------------------


def set_sidereal_mode(ayanamsa_id: int) -> None:
    """Set the ayanamsa for subsequent sidereal calculations.

    ayanamsa_id: e.g., swe.SIDM_LAHIRI.
    Must be called before any sidereal calc_ut.
    """
    swe.set_sid_mode(ayanamsa_id)


def get_ayanamsa(jd_ut: float) -> float:
    """Return the ayanamsa value in degrees for the given Julian Day."""
    return swe.get_ayanamsa_ut(jd_ut)

from datetime import UTC, datetime, timedelta
# ---------------------------------------------------------------------------
# Datetime-based Julian Day conversion
# ---------------------------------------------------------------------------

def utc_datetime_to_jd(utc_dt: datetime) -> float:
    """Convert an aware UTC datetime to Julian Day number.

    The input MUST have a zero UTC offset (UTC). This function rejects naive
    datetimes and non-UTC timezones to prevent silent errors.
    """
    if utc_dt.tzinfo is None or utc_dt.utcoffset() != timedelta(0):
        raise ValueError(
            f"utc_datetime_to_jd requires a UTC timezone-aware datetime. "
            f"Got {utc_dt.tzinfo!r}. Convert to UTC before calling."
        )

    utc_dt = utc_dt.astimezone(UTC)

    # Decimal hour: hour + minute/60 + second/3600 + microsecond/3.6e9
    decimal_hour = (
        utc_dt.hour
        + utc_dt.minute / 60.0
        + utc_dt.second / 3600.0
        + utc_dt.microsecond / 3_600_000_000.0
    )

    return swe.julday(
        utc_dt.year,
        utc_dt.month,
        utc_dt.day,
        decimal_hour,
        swe.GREG_CAL,
    )



def jd_to_utc_datetime(jd: float) -> datetime:
    """Convert a Julian Day number to an aware UTC datetime.

    Uses swe.revjul() to extract calendar components. The returned
    datetime is rounded to the nearest microsecond.

    Inverse of utc_datetime_to_jd for validation and debugging.
    """
    year, month, day, decimal_hour = swe.revjul(jd, swe.GREG_CAL)

    # Extract integer hours and remaining fraction
    hour = int(decimal_hour)
    remaining = (decimal_hour - hour) * 60.0
    minute = int(remaining)
    second_float = (remaining - minute) * 60.0
    second = int(second_float)
    microsecond = round((second_float - second) * 1_000_000)

    # Handle microsecond overflow (e.g., 999999.6 rounds to 1000000)
    if microsecond >= 1_000_000:
        microsecond -= 1_000_000
        second += 1
    if second >= 60:
        second -= 60
        minute += 1
    if minute >= 60:
        minute -= 60
        hour += 1
    if hour >= 24:
        hour -= 24
        # Day rollover is handled by swe.revjul already; this case
        # should not occur in practice, but the guard prevents corruption.

    return datetime(
        year, month, day, hour, minute, second, microsecond, tzinfo=UTC
    )


# ---------------------------------------------------------------------------
# Sidereal calculations
# ---------------------------------------------------------------------------

# Swiss Ephemeris flag constants.
# These are stable across pysweph versions; defined here to avoid
# importing swe constants directly in test files.
SEFLG_SWIEPH = 2
SEFLG_SPEED = 256
SEFLG_SIDEREAL = 65536

_SIDEREAL_FLAGS = SEFLG_SWIEPH | SEFLG_SPEED | SEFLG_SIDEREAL


def _ensure_lahiri_mode() -> None:
    """Activate Lahiri ayanamsa. Idempotent.

    Must be called before any sidereal calc_ut(). Swiss Ephemeris
    stores sidereal mode as global state; setting it every time
    guarantees correctness even if another module changed it.
    """
    swe.set_sid_mode(swe.SIDM_LAHIRI)


def sidereal_planet_position(jd_ut: float, planet: Planet) -> PlanetPosition:
    """Calculate a single planet's sidereal position using Lahiri ayanamsa.

    For Rahu, pass Planet.MEAN_NODE (10). Ketu is not calculated here;
    use sidereal_graha_positions() for the full nine-graha set.
    """
    _ensure_lahiri_mode()
    return calc_planet_position(jd_ut, planet, _SIDEREAL_FLAGS)

def _node_planet_id(node_type: NodeType) -> Planet:
    """Map NodeType to the Swiss Ephemeris planet ID."""
    if node_type == NodeType.MEAN:
        return Planet.MEAN_NODE
    if node_type == NodeType.TRUE:
        # True node has no enum member in Planet (which only has MEAN_NODE).
        # Use the raw Planet enum with value 11 via a direct int cast.
        return Planet(11)  # swe.TRUE_NODE
    raise ValueError(f"Unknown node type: {node_type}")

def sidereal_graha_positions(
    jd_ut: float,
    config: AstrologyConfig | None = None,
) -> dict[Graha, PlanetPosition]:
    """Calculate sidereal positions for all nine grahas.

    config: convention bundle. If None, uses the project default
    (Mean nodes, Lahiri ayanamsa — the latter is applied by
    _ensure_lahiri_mode() regardless of config because Phase 3.9
    has not yet added ayanamsa configurability).

    Rahu uses the node type from config. Ketu is derived as
    (Rahu + 180°) % 360°.
    """
    if config is None:
        config = AstrologyConfig()

    _ensure_lahiri_mode()

    positions: dict[Graha, PlanetPosition] = {}
    for graha in (
        Graha.SUN,
        Graha.MOON,
        Graha.MARS,
        Graha.MERCURY,
        Graha.JUPITER,
        Graha.VENUS,
        Graha.SATURN,
    ):
        pos = calc_planet_position(jd_ut, Planet(graha.value), _SIDEREAL_FLAGS)
        positions[graha] = pos

    # Rahu per config
    node_planet = _node_planet_id(config.node_type)
    rahu = calc_planet_position(jd_ut, node_planet, _SIDEREAL_FLAGS)
    positions[Graha.RAHU] = rahu

    # Ketu derived
    ketu_longitude = (rahu.longitude + 180.0) % 360.0
    positions[Graha.KETU] = PlanetPosition(
        longitude=ketu_longitude,
        latitude=-rahu.latitude,
        distance=rahu.distance,
        speed_longitude=rahu.speed_longitude,
    )

    return positions


# At the bottom of adapter.py, after the sidereal functions:

def get_lahiri_ayanamsa(jd_ut: float) -> float:
    """Return the Lahiri ayanamsa value in degrees for the given JD.

    Deprecated: use app.domain.ephemeris.ayanamsa.lahiri_ayanamsa directly.
    Kept here for backward compatibility with Phase 3.5 tests.
    """
    from app.domain.ephemeris.ayanamsa import lahiri_ayanamsa
    _ensure_lahiri_mode()
    return lahiri_ayanamsa(jd_ut)

from app.domain.ephemeris.types import AscendantResult

def sidereal_ascendant(
    jd_ut: float,
    latitude: float,
    longitude: float,
) -> AscendantResult:

    if not math.isfinite(latitude) or not -90.0 <= latitude <= 90.0:
        raise RuntimeError(
        f"house calculation failed: invalid latitude {latitude}"
    )

    if not math.isfinite(longitude) or not -180.0 <= longitude <= 180.0:
        raise RuntimeError(
            f"house calculation failed: invalid longitude {longitude}"
    )


    """Calculate the sidereal Ascendant (Lagna) using Lahiri ayanamsa.

    Uses swe.houses_ex() with SEFLG_SIDEREAL so Swiss Ephemeris applies
    the active ayanamsa internally. This guarantees the Ascendant uses
    the same sidereal frame as planetary positions.

    latitude: geographic latitude in degrees (-90 to +90).
    longitude: geographic longitude in degrees (-180 to +180).

    Returns an AscendantResult with the Ascendant longitude and sign.

    Raises RuntimeError if house calculation fails (e.g., invalid latitude).
    """
    _ensure_lahiri_mode()

    # swe.houses_ex() accepts a flags parameter; SEFLG_SIDEREAL returns
    # the sidereal frame with the active ayanamsa subtracted.
    # House system code: b'W' for Whole Sign (the project default).
    # We only need the Ascendant; the cusps are not used here.
    try:
        cusps, ascmc = swe.houses_ex(
            jd_ut,
            latitude,
            longitude,
            b'W',
            swe.FLG_SIDEREAL,  # includes SEFLG_SIDEREAL | SEFLG_SWIEPH | SEFLG_SPEED
        )
    except swe.Error as exc:
        raise RuntimeError(
            f"Swiss Ephemeris house calculation failed: {exc}"
        ) from exc

    # ascmc[0] = Ascendant, ascmc[1] = MC.
    # Both are already sidereal because of SEFLG_SIDEREAL.
    asc_lon = ascmc[0] % 360.0
    mc_lon = ascmc[1] % 360.0

    # Sign index: 0 = Aries (0-30°), 1 = Taurus (30-60°), etc.
    sign_index = int(asc_lon // 30.0)
    degree_in_sign = asc_lon - (sign_index * 30.0)

    return AscendantResult(
        longitude=asc_lon,
        sign_index=sign_index,
        degree_in_sign=degree_in_sign,
        mc_longitude=mc_lon,
    )