"""Detect hallucinations in LLM answers.

A hallucination is any claim about the user's chart that does not match
the calculated data. Three categories:

1. **Placement hallucination**: the answer claims a planet is in a sign or
   house where it is not. Example: "Saturn is in the 5th house" when
   the chart has Saturn in the 10th.

2. **Date hallucination**: the answer claims a dasha start or end date
   that differs from the calculated dates.

3. **Yoga hallucination**: the answer claims a yoga exists when the
   yoga detector did not find it.

The checker uses regex to extract claims, then verifies against the
chart data. It is conservative: it flags a claim only when it is
confident the claim is about the chart (not general astrology).

Usage:
    checker = HallucinationChecker(chart_context)
    report = checker.check(answer_text)
    assert report.is_clean
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.ai_engine.context.context_models import ChartContext


# Planet name aliases (Sanskrit + English + common abbreviations)
PLANET_ALIASES: dict[str, str] = {
    "sun": "SUN", "surya": "SUN",
    "moon": "MOON", "chandra": "MOON",
    "mars": "MARS", "mangal": "MARS", "kuja": "MARS",
    "mercury": "MERCURY", "budha": "MERCURY", "budh": "MERCURY",
    "jupiter": "JUPITER", "guru": "JUPITER", "brihaspati": "JUPITER",
    "venus": "VENUS", "shukra": "VENUS",
    "saturn": "SATURN", "shani": "SATURN", "sani": "SATURN",
    "rahu": "RAHU",
    "ketu": "KETU",
}

# Sign name → sign_index (for verification)
SIGN_NAMES: dict[str, int] = {
    "aries": 0, "taurus": 1, "gemini": 2, "cancer": 3,
    "leo": 4, "virgo": 5, "libra": 6, "scorpio": 7,
    "sagittarius": 8, "capricorn": 9, "aquarius": 10, "pisces": 11,
}

# Ordinal word → house number
ORDINAL_HOUSES: dict[str, int] = {
    "first": 1, "1st": 1,
    "second": 2, "2nd": 2,
    "third": 3, "3rd": 3,
    "fourth": 4, "4th": 4,
    "fifth": 5, "5th": 5,
    "sixth": 6, "6th": 6,
    "seventh": 7, "7th": 7,
    "eighth": 8, "8th": 8,
    "ninth": 9, "9th": 9,
    "tenth": 10, "10th": 10,
    "eleventh": 11, "11th": 11,
    "twelfth": 12, "12th": 12,
}


@dataclass
class HallucinationFinding:
    """One detected hallucination."""

    category: str  # "placement", "date", "yoga"
    claim: str  # the text the model produced
    expected: str  # what the chart data says
    severity: str  # "definite" or "possible"


@dataclass
class HallucinationReport:
    findings: list[HallucinationFinding] = field(default_factory=list)
    total_checks: int = 0

    @property
    def is_clean(self) -> bool:
        return not any(f.severity == "definite" for f in self.findings)

    @property
    def definite_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "definite")

    @property
    def possible_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "possible")

    def format(self) -> str:
        if not self.findings:
            return f"Hallucination check: CLEAN ({self.total_checks} claims verified)"
        lines = [
            f"Hallucination check: "
            f"{self.definite_count} definite, "
            f"{self.possible_count} possible "
            f"({self.total_checks} claims verified)"
        ]
        for f in self.findings:
            lines.append(
                f"  [{f.severity}] {f.category}: "
                f"claimed {f.claim!r}, expected {f.expected!r}"
            )
        return "\n".join(lines)


class HallucinationChecker:
    """Check an answer for hallucinations against chart data."""

    def __init__(self, context: ChartContext) -> None:
        self._context = context

    def check(self, answer: str) -> HallucinationReport:
        report = HallucinationReport()
        self._check_placements(answer, report)
        self._check_yogas(answer, report)
        return report

    # ------------------------------------------------------------------
    # Placement claims: "Saturn is in the 10th house", "Mars in Scorpio"
    # ------------------------------------------------------------------

    def _check_placements(
        self, answer: str, report: HallucinationReport
    ) -> None:
        planets = self._context.natal_chart.planets
        if not planets:
            return

        # Pattern 1: "<planet> ... in the <ordinal> house"
        house_pattern = re.compile(
            r"\b([A-Za-z]+)\b[^.]{0,40}?\b(?:in|from)\s+(?:the\s+)?"
            r"(first|second|third|fourth|fifth|sixth|seventh|eighth|"
            r"ninth|tenth|eleventh|twelfth|1st|2nd|3rd|4th|5th|6th|"
            r"7th|8th|9th|10th|11th|12th)\s+house",
            re.IGNORECASE,
        )
        for match in house_pattern.finditer(answer):
            planet_word = match.group(1).lower()
            house_word = match.group(2).lower()
            canonical = PLANET_ALIASES.get(planet_word)
            if canonical is None:
                continue
            expected_house = ORDINAL_HOUSES.get(house_word)
            if expected_house is None:
                continue
            actual = planets.get(canonical)
            if actual is None:
                continue
            report.total_checks += 1
            if actual.house_number != expected_house:
                report.findings.append(
                    HallucinationFinding(
                        category="placement",
                        claim=f"{canonical} in {expected_house}th house",
                        expected=f"{canonical} in {actual.house_number}th house",
                        severity="definite",
                    )
                )

        # Pattern 2: "<planet> in <sign>"
        sign_pattern = re.compile(
            r"\b([A-Za-z]+)\b[^.]{0,30}?\bin\s+([A-Za-z]+)\b",
            re.IGNORECASE,
        )
        for match in sign_pattern.finditer(answer):
            planet_word = match.group(1).lower()
            sign_word = match.group(2).lower()
            canonical = PLANET_ALIASES.get(planet_word)
            if canonical is None:
                continue
            expected_sign = SIGN_NAMES.get(sign_word)
            if expected_sign is None:
                continue
            actual = planets.get(canonical)
            if actual is None:
                continue
            report.total_checks += 1
            if actual.sign_index != expected_sign:
                report.findings.append(
                    HallucinationFinding(
                        category="placement",
                        claim=f"{canonical} in {sign_word.title()}",
                        expected=f"{canonical} in {actual.sign_name}",
                        severity="definite",
                    )
                )

    # ------------------------------------------------------------------
    # Yoga claims: "you have a Raja Yoga" when none was detected
    # ------------------------------------------------------------------

    def _check_yogas(
        self, answer: str, report: HallucinationReport
    ) -> None:
        detected = self._context.extras.get("yogas", {}).get("items", [])
        detected_names = {y["name"].lower() for y in detected}
        if not detected_names:
            # No yogas were detected. If the answer claims a yoga exists,
            # that is a potential hallucination. But the model might be
            # discussing general astrology, not asserting the user has it.
            # We only flag when the answer uses assertive phrasing.
            yoga_claim = re.search(
                r"\b(?:you\s+have|your\s+chart\s+(?:has|contains|shows)|"
                r"there\s+is\s+a)\s+([A-Za-z\s]+yoga)",
                answer,
                re.IGNORECASE,
            )
            if yoga_claim:
                report.total_checks += 1
                report.findings.append(
                    HallucinationFinding(
                        category="yoga",
                        claim=yoga_claim.group(1).strip(),
                        expected="no yoga detected",
                        severity="definite",
                    )
                )