"""In-process cache for transit positions.

Caches transit_positions_at() and transit_retrograde_at() by
rounding the Julian Day to the nearest hour. This avoids redundant
ephemeris calls when the same date is queried repeatedly.

Cache is an LRU with a maximum size. When full, the least recently
used entry is evicted.

No TTL. The cache is cleared on application startup and can be
cleared manually via the API.
"""

from collections import OrderedDict
from datetime import datetime

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import utc_datetime_to_jd
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.positions import (
    transit_positions_at,
    transit_retrograde_at,
)


class TransitCache:
    """LRU cache for transit positions and retrograde flags.

    Key: (jd_rounded_to_hour, config_fingerprint).
    Value: dict[Graha, PlanetPosition] or dict[Graha, bool].
    """

    def __init__(self, max_size: int = 1000) -> None:
        self._max_size = max_size
        self._positions: OrderedDict[tuple, dict[Graha, PlanetPosition]] = OrderedDict()
        self._retrogrades: OrderedDict[tuple, dict[Graha, bool]] = OrderedDict()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _key(target_datetime: datetime, config: AstrologyConfig) -> tuple:
        """Cache key: JD rounded to hour + config fingerprint."""
        jd = utc_datetime_to_jd(target_datetime)
        jd_rounded = round(jd * 24) / 24  # nearest hour
        return (jd_rounded, config.node_type.value, config.dasha_year_days)

    def get_positions(
        self, target_datetime: datetime, config: AstrologyConfig | None = None
    ) -> dict[Graha, PlanetPosition]:
        """Return positions, using cache if available."""
        if config is None:
            config = AstrologyConfig()
        key = self._key(target_datetime, config)

        if key in self._positions:
            self._hits += 1
            self._positions.move_to_end(key)
            return self._positions[key]

        self._misses += 1
        positions = transit_positions_at(target_datetime, config)
        self._positions[key] = positions
        if len(self._positions) > self._max_size:
            self._positions.popitem(last=False)
        return positions

    def get_retrogrades(
        self, target_datetime: datetime, config: AstrologyConfig | None = None
    ) -> dict[Graha, bool]:
        """Return retrograde flags, using cache if available."""
        if config is None:
            config = AstrologyConfig()
        key = self._key(target_datetime, config)

        if key in self._retrogrades:
            self._hits += 1
            self._retrogrades.move_to_end(key)
            return self._retrogrades[key]

        self._misses += 1
        retrogrades = transit_retrograde_at(target_datetime, config)
        self._retrogrades[key] = retrogrades
        if len(self._retrogrades) > self._max_size:
            self._retrogrades.popitem(last=False)
        return retrogrades

    def stats(self) -> dict:
        """Return cache statistics."""
        return {
            "hits": self._hits,
            "misses": self._misses,
            "positions_size": len(self._positions),
            "retrogrades_size": len(self._retrogrades),
            "max_size": self._max_size,
        }

    def clear(self) -> None:
        """Clear all cache entries and reset statistics."""
        self._positions.clear()
        self._retrogrades.clear()
        self._hits = 0
        self._misses = 0


# Module-level singleton. Initialized at app startup.
_cache: TransitCache | None = None


def get_transit_cache() -> TransitCache:
    """Return the global TransitCache. Raises if not initialized."""
    if _cache is None:
        raise RuntimeError(
            "TransitCache is not initialized. "
            "Ensure initialize_transit_cache() ran at startup."
        )
    return _cache


def initialize_transit_cache(max_size: int = 1000) -> None:
    """Initialize the global TransitCache."""
    global _cache
    _cache = TransitCache(max_size=max_size)