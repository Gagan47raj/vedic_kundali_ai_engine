"""Central astrological convention configuration.

Every calculation function that depends on a convention (ayanamsa,
node type, house system, dasha year length) must accept an
AstrologyConfig instance. Do not hardcode conventions in calculation
modules.

Phase 3.9 introduces only the fields needed now. Later phases extend
this dataclass with house_system, dasha_year_days, chart_format.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import NodeType


@dataclass(frozen=True)
class AstrologyConfig:
    """Immutable convention bundle.

    Defaults match the Phase 0 lock:
    - Lahiri ayanamsa
    - Mean Rahu/Ketu
    - 365.2425-day Vimshottari year (used in Phase 6, not yet referenced)
    """

    node_type: NodeType = NodeType.MEAN
    dasha_year_days: float = 365.2425