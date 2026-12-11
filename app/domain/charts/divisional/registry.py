"""Registry mapping chart type strings to builder functions."""

from typing import Callable

from app.domain.charts.divisional.d2 import build_d2_chart
from app.domain.charts.divisional.d3 import build_d3_chart
from app.domain.charts.divisional.d4 import build_d4_chart
from app.domain.charts.divisional.d7 import build_d7_chart
from app.domain.charts.divisional.d9 import build_d9_chart
from app.domain.charts.divisional.d10 import build_d10_chart
from app.domain.charts.divisional.d12 import build_d12_chart
from app.domain.charts.divisional.d16 import build_d16_chart
from app.domain.charts.divisional.d20 import build_d20_chart
from app.domain.charts.divisional.d24 import build_d24_chart
from app.domain.charts.divisional.d27 import build_d27_chart
from app.domain.charts.divisional.d30 import build_d30_chart
from app.domain.charts.divisional.d40 import build_d40_chart
from app.domain.charts.divisional.d45 import build_d45_chart
from app.domain.charts.divisional.d60 import build_d60_chart
from app.domain.charts.divisional.types import DivisionalChart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition


ChartBuilder = Callable[
    [AscendantResult, dict[Graha, PlanetPosition]], DivisionalChart
]

DIVISIONAL_BUILDERS: dict[str, ChartBuilder] = {
    "d2": build_d2_chart,
    "d3": build_d3_chart,
    "d4": build_d4_chart,
    "d7": build_d7_chart,
    "d9": build_d9_chart,
    "d10": build_d10_chart,
    "d12": build_d12_chart,
    "d16": build_d16_chart,
    "d20": build_d20_chart,
    "d24": build_d24_chart,
    "d27": build_d27_chart,
    "d30": build_d30_chart,
    "d40": build_d40_chart,
    "d45": build_d45_chart,
    "d60": build_d60_chart,
}

SUPPORTED_CHART_TYPES: tuple[str, ...] = tuple(DIVISIONAL_BUILDERS.keys())


def get_builder(chart_type: str) -> ChartBuilder | None:
    """Return the builder for a chart type, or None if unsupported."""
    return DIVISIONAL_BUILDERS.get(chart_type)