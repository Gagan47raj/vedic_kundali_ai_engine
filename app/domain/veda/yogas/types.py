"""Common types for Yoga detection."""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


@dataclass(frozen=True)
class YogaResult:
    """A detected Yoga.

    name: the Yoga name.
    category: the category (Raja, Dhana, Mahapurusha, Nabhasa).
    planets: the planets involved.
    description: human-readable description.
    strength: a qualitative strength indicator (strong, moderate, weak).
    """
    name: str
    category: str
    planets: tuple[Graha, ...]
    description: str
    strength: str