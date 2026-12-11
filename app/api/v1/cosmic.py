"""Cosmic Explorer API routes (v1).

Provides astronomical data for the Cosmic Explorer frontend:
- Heliocentric planetary positions (solar system view)
- Geocentric sidereal positions (astrological sky view)
- Orbital elements
- Ephemeris ranges
"""
import math
from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.deps import get_current_user_id, get_profile_service
from app.domain.ephemeris.adapter import (
    calculate_houses,
    get_ayanamsa,
    julian_day,
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, NodeType
from app.schemas.cosmic import (
    GeocentricPositionsResponse,
    HeliocentricPositionsResponse,
    OrbitalElementsResponse,
    EphemerisRangeResponse,
)
from app.services.profile_service import ProfileService

# Swiss Ephemeris for heliocentric calculations
import swisseph as swe

from app.domain.ephemeris.types import Planet, PlanetPosition
from app.domain.ephemeris.adapter import calc_planet_position, utc_datetime_to_jd

router = APIRouter(prefix="/cosmic", tags=["cosmic"])


# Heliocentric flags for Swiss Ephemeris
SEFLG_SWIEPH = 2
SEFLG_SPEED = 256
SEFLG_HELIOCENTRIC = 4

_HELIOCENTRIC_FLAGS = SEFLG_SWIEPH | SEFLG_SPEED | SEFLG_HELIOCENTRIC


def get_heliocentric_planet_position(jd_ut: float, planet: int | Planet) -> PlanetPosition:
    """Calculate a planet's heliocentric position."""
    result = swe.calc_ut(jd_ut, int(planet), _HELIOCENTRIC_FLAGS)
    
    # Parse result similar to calc_planet_position
    if isinstance(result, tuple) and len(result) == 3:
        values, returned_flags, error = result
    elif isinstance(result, tuple) and len(result) == 2:
        values, metadata = result
    else:
        values = result

    if not isinstance(values, (tuple, list)) or len(values) < 3:
        raise RuntimeError(f"Invalid heliocentric position")

    return PlanetPosition(
        longitude=float(values[0]),
        latitude=float(values[1]),
        distance=float(values[2]),
        speed_longitude=float(values[3]) if len(values) > 3 else 0.0,
    )


async def get_cosmic_service(
    profile_service: ProfileService = Depends(get_profile_service),
):
    """Dependency for cosmic service (placeholder for future service class)."""
    return profile_service


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """Health check endpoint for Cosmic Explorer API."""
    return {"status": "ok", "service": "cosmic-explorer"}



@router.get(
    "/heliocentric",
    response_model=HeliocentricPositionsResponse,
    summary="Get heliocentric planetary positions",
    description="Returns planetary positions in heliocentric (Sun-centered) coordinates for solar system visualization.",
)
async def get_heliocentric_positions(
    at: datetime = Query(..., description="ISO 8601 datetime for positions (UTC)"),
    user_id: str = Depends(get_current_user_id),
):
    """Get heliocentric positions for all planets at a given datetime."""

    try:
        jd_ut = utc_datetime_to_jd(at)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    planets = [
        (Planet.MERCURY, "MERCURY"),
        (Planet.VENUS, "VENUS"),
        (Planet.MARS, "MARS"),
        (Planet.JUPITER, "JUPITER"),
        (Planet.SATURN, "SATURN"),
        (swe.URANUS, "URANUS"),
        (swe.NEPTUNE, "NEPTUNE"),
    ]

    orbital_periods = {
        "MERCURY": 87.97,
        "VENUS": 224.7,
        "EARTH": 365.25,
        "MARS": 687.0,
        "JUPITER": 4332.59,
        "SATURN": 10759.22,
        "URANUS": 30688.5,
        "NEPTUNE": 60195.0,
    }

    planet_data = []

    # Calculate Earth from the reversed geocentric Sun vector.
    # Swiss Ephemeris does not calculate Earth's heliocentric position
    # directly using the HELIOCENTRIC flag.
    try:
        sun_result, _ = swe.calc_ut(
            jd_ut,
            swe.SUN,
            swe.SEFLG_SWIEPH | swe.SEFLG_SPEED,
        )

        sun_lon, sun_lat, earth_distance, sun_speed = sun_result[:4]

        # Reverse the geocentric Sun vector to obtain Earth's
        # heliocentric position.
        earth_lon = (sun_lon + 180.0) % 360.0
        earth_lat = -sun_lat

        lon_rad = math.radians(earth_lon)
        lat_rad = math.radians(earth_lat)

        r = earth_distance

        earth_x = r * math.cos(lat_rad) * math.cos(lon_rad)
        earth_y = r * math.cos(lat_rad) * math.sin(lon_rad)
        earth_z = r * math.sin(lat_rad)

        earth_speed = (
            abs(sun_speed)
            * r
            * 149597870.7
            / 86400.0
            * (math.pi / 180.0)
        )

        planet_data.append({
            "name": "EARTH",
            "x": earth_x,
            "y": earth_y,
            "z": earth_z,
            "distance_au": r,
            "orbital_period_days": orbital_periods["EARTH"],
            "orbital_speed_km_s": round(earth_speed, 2),
        })

    except Exception as e:
        print(f"Warning: Failed to calculate heliocentric position for EARTH: {e}")

    # Calculate the remaining planets.
    for planet_enum, name in planets:
        try:
            pos = get_heliocentric_planet_position(jd_ut, planet_enum)

            lon_rad = math.radians(pos.longitude)
            lat_rad = math.radians(pos.latitude)

            r = pos.distance

            # Convert spherical ecliptic coordinates to Cartesian coordinates.
            x = r * math.cos(lat_rad) * math.cos(lon_rad)
            y = r * math.cos(lat_rad) * math.sin(lon_rad)
            z = r * math.sin(lat_rad)

            # Approximate tangential orbital speed.
            orbital_speed_km_s = (
                abs(pos.speed_longitude)
                * r
                * 149597870.7
                / 86400.0
                * (math.pi / 180.0)
            )

            planet_data.append({
                "name": name,
                "x": x,
                "y": y,
                "z": z,
                "distance_au": r,
                "orbital_period_days": orbital_periods[name],
                "orbital_speed_km_s": round(orbital_speed_km_s, 2),
            })

        except Exception as e:
            print(
                f"Warning: Failed to calculate heliocentric position "
                f"for {name}: {e}"
            )
            continue

    return HeliocentricPositionsResponse(
        date=at.isoformat(),
        planets=planet_data,
    )



@router.get(
    "/geocentric",
    response_model=GeocentricPositionsResponse,
    summary="Get geocentric sidereal planetary positions",
    description="Returns planetary positions in geocentric sidereal coordinates (Lahiri ayanamsa) for astrological sky view.",
)
async def get_geocentric_positions(
    at: datetime = Query(..., description="ISO 8601 datetime for positions (UTC)"),
    profile_id: Optional[str] = Query(None, description="Profile ID for ascendant calculation"),
    user_id: str = Depends(get_current_user_id),
    profile_service: ProfileService = Depends(get_profile_service),
):
    """Get geocentric sidereal positions for all planets at a given datetime."""
    try:
        jd_ut = utc_datetime_to_jd(at)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    config = AstrologyConfig()
    positions = sidereal_graha_positions(jd_ut, config)
    ayanamsa = get_ayanamsa(jd_ut)

    # Convert positions to response format
    planets_dict = {}
    for graha in [
        Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
        Graha.JUPITER, Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU
    ]:
        pos = positions.get(graha)
        if pos:
            sign_index = int(pos.longitude // 30) % 12
            sign_names = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                          "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
            sign_name = sign_names[sign_index]
            degree_in_sign = pos.longitude - (sign_index * 30)
            
            # Get nakshatra
            nakshatra_span = 360.0 / 27.0
            nakshatra_index = int(pos.longitude / nakshatra_span) % 27
            nakshatra_names = [
                "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
                "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
                "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
                "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
                "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
            ]
            nakshatra_name = nakshatra_names[nakshatra_index]
            pada = int((pos.longitude % nakshatra_span) / (nakshatra_span / 4)) + 1

            # Speed
            speed = pos.speed_longitude if hasattr(pos, 'speed_longitude') else 0.0
            
            # Retrograde
            retrograde = speed < 0

            planets_dict[graha.name] = {
                "longitude": round(pos.longitude, 6),
                "latitude": round(pos.latitude, 6) if pos.latitude else 0.0,
                "speed": round(speed, 6),
                "retrograde": retrograde,
                "sign_index": sign_index,
                "sign_name": sign_name,
                "degree_in_sign": round(degree_in_sign, 6),
                "nakshatra": nakshatra_name,
                "pada": pada,
            }

    # Add Rahu and Ketu explicitly
    rahu_pos = positions.get(Graha.RAHU)
    ketu_pos = positions.get(Graha.KETU)

    # Ascendant - need profile for location
    ascendant = None
    if profile_id:
        profile = await profile_service.get_profile(profile_id = profile_id, user_id = user_id)
        if profile:
            asc = sidereal_ascendant(jd_ut, profile.latitude, profile.longitude)
            ascendant = {
                "longitude": round(asc.longitude, 6),
                "sign_index": asc.sign_index,
                "sign_name": ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                              "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"][asc.sign_index],
                "degree_in_sign": round(asc.degree_in_sign, 6),
            }

    return GeocentricPositionsResponse(
        date=at.isoformat(),
        ayanamsa="Lahiri",
        ayanamsa_value=round(ayanamsa, 6),
        planets=planets_dict,
        ascendant=ascendant,
        rahu={"longitude": round(positions[Graha.RAHU].longitude, 6) if Graha.RAHU in positions else 0} if Graha.RAHU in positions else None,
        ketu={"longitude": round(positions[Graha.KETU].longitude, 6) if Graha.KETU in positions else 0} if Graha.KETU in positions else None,
    )


@router.get(
    "/orbital-elements",
    response_model=OrbitalElementsResponse,
    summary="Get orbital elements for all planets",
    description="Returns orbital elements (semi-major axis, eccentricity, inclination, etc.) for solar system visualization.",
)
async def get_orbital_elements():
    """Return orbital elements for all planets."""
    # These are standard J2000 orbital elements
    elements = [
        {
            "name": "MERCURY",
            "semi_major_axis_au": 0.387098,
            "eccentricity": 0.205630,
            "inclination_deg": 7.00487,
            "longitude_of_ascending_node_deg": 48.33167,
            "argument_of_perihelion_deg": 29.12428,
            "mean_anomaly_deg": 174.796,
            "orbital_period_days": 87.969,
        },
        {
            "name": "VENUS",
            "semi_major_axis_au": 0.723332,
            "eccentricity": 0.006772,
            "inclination_deg": 3.39471,
            "longitude_of_ascending_node_deg": 76.68069,
            "argument_of_perihelion_deg": 54.884,
            "mean_anomaly_deg": 50.416,
            "orbital_period_days": 224.701,
        },
        {
            "name": "EARTH",
            "semi_major_axis_au": 1.000000,
            "eccentricity": 0.0167086,
            "inclination_deg": 0.00005,
            "longitude_of_ascending_node_deg": 0.0,
            "argument_of_perihelion_deg": 102.94719,
            "mean_anomaly_deg": 357.529,
            "orbital_period_days": 365.256,
        },
        {
            "name": "MARS",
            "semi_major_axis_au": 1.523662,
            "eccentricity": 0.093412,
            "inclination_deg": 1.85061,
            "longitude_of_ascending_node_deg": 49.57854,
            "argument_of_perihelion_deg": 286.502,
            "mean_anomaly_deg": 19.412,
            "orbital_period_days": 686.980,
        },
        {
            "name": "JUPITER",
            "semi_major_axis_au": 5.203363,
            "eccentricity": 0.048392,
            "inclination_deg": 1.30530,
            "longitude_of_ascending_node_deg": 100.55615,
            "argument_of_perihelion_deg": 273.867,
            "mean_anomaly_deg": 19.875,
            "orbital_period_days": 4332.589,
        },
        {
            "name": "SATURN",
            "semi_major_axis_au": 9.537070,
            "eccentricity": 0.05415060,
            "inclination_deg": 2.485240,
            "longitude_of_ascending_node_deg": 113.71504,
            "argument_of_perihelion_deg": 339.392,
            "mean_anomaly_deg": 317.020,
            "orbital_period_days": 10759.22,
        },
        {
            "name": "URANUS",
            "semi_major_axis_au": 19.19126,
            "eccentricity": 0.04716771,
            "inclination_deg": 0.76986,
            "longitude_of_ascending_node_deg": 74.22988,
            "argument_of_perihelion_deg": 97.861,
            "mean_anomaly_deg": 146.339,
            "orbital_period_days": 30688.5,
        },
        {
            "name": "NEPTUNE",
            "semi_major_axis_au": 30.06896,
            "eccentricity": 0.00858587,
            "inclination_deg": 1.76917,
            "longitude_of_ascending_node_deg": 131.72169,
            "argument_of_perihelion_deg": 272.846,
            "mean_anomaly_deg": 259.186,
            "orbital_period_days": 60195,
        },
    ]

    return OrbitalElementsResponse(planets=elements)


@router.get(
    "/ephemeris",
    response_model=EphemerisRangeResponse,
    summary="Get ephemeris for a date range",
    description="Returns planetary positions for multiple dates in a range for animation playback.",
)
async def get_ephemeris_range(
    from_date: datetime = Query(..., alias="from", description="Start date (ISO 8601)"),
    to_date: datetime = Query(..., alias="to", description="End date (ISO 8601)"),
    step_hours: int = Query(default=24, ge=1, le=168, description="Step in hours"),
    user_id: str = Depends(get_current_user_id),
):
    """Get ephemeris data for a date range."""
    if from_date >= to_date:
        raise HTTPException(status_code=400, detail="From date must be before to date")
    
    if (to_date - from_date).days > 365 * 10:
        raise HTTPException(status_code=400, detail="Date range too large (max 10 years)")

    steps = []
    current = from_date
    step_delta = timedelta(hours=step_hours)
    max_steps = 500
    step_count = 0

    while current <= to_date and step_count < max_steps:
        try:
            jd_ut = utc_datetime_to_jd(current)
            config = AstrologyConfig()
            positions = sidereal_graha_positions(jd_ut, config)

            planets_data = {}
            for graha in [Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
                          Graha.JUPITER, Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU]:
                pos = positions.get(graha)
                if pos:
                    planets_data[graha.name] = {
                        "longitude": round(pos.longitude, 6),
                        "latitude": round(pos.latitude, 6) if pos.latitude else 0.0,
                        "speed": round(pos.speed_longitude, 6) if hasattr(pos, 'speed_longitude') else 0.0,
                    }

            steps.append({
                "date": current.isoformat(),
                "planets": planets_data,
            })
        except Exception as e:
            print(f"Error calculating ephemeris for {current}: {e}")
            continue

        current += step_delta
        step_count += 1

    return EphemerisRangeResponse(
        from_date=from_date.isoformat(),
        to_date=to_date.isoformat(),
        step_hours=step_hours,
        steps=steps,
    )