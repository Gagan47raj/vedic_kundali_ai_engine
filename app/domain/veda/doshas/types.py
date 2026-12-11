"""Common types for Dosha detection."""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


@dataclass(frozen=True)
class DoshaResult:
    """A detected Dosha.

    name: the Dosha name.
    severity: severity level (Strong, Moderate, Mild, Cancelled).
    planets: the planets involved.
    houses: the houses involved.
    description: human-readable description.
    """
    name: str
    severity: str
    planets: tuple[Graha, ...]
    houses: tuple[int, ...]
    description: str