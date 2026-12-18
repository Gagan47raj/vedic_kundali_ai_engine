"""Measure end-to-end response latency per intent.

For each intent, run the orchestrator with a sample question and measure
wall-clock time. Compare against the configured timeout and report.

The benchmark is marked integration because it requires:
- real Ollama (for generation),
- real MongoDB (for snapshot and memory),
- real Chroma (for retrieval).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from app.ai_engine.orchestration.orchestrator import Orchestrator


@dataclass
class LatencyResult:
    intent: str
    question: str
    latency_ms: float


@dataclass
class LatencyReport:
    results: list[LatencyResult] = field(default_factory=list)
    timeout_ms: float = 120_000.0

    @property
    def max_ms(self) -> float:
        return max((r.latency_ms for r in self.results), default=0.0)

    @property
    def avg_ms(self) -> float:
        if not self.results:
            return 0.0
        return sum(r.latency_ms for r in self.results) / len(self.results)

    @property
    def over_budget(self) -> list[LatencyResult]:
        return [r for r in self.results if r.latency_ms > self.timeout_ms]

    def format(self) -> str:
        lines = [
            f"Latency benchmark over {len(self.results)} intents",
            f"  Max: {self.max_ms:.0f} ms",
            f"  Avg: {self.avg_ms:.0f} ms",
            f"  Over budget ({self.timeout_ms:.0f} ms): "
            f"{len(self.over_budget)}",
        ]
        for r in sorted(self.results, key=lambda r: -r.latency_ms):
            lines.append(
                f"  {r.intent:24s} {r.latency_ms:8.0f} ms"
            )
        return "\n".join(lines)


async def run_latency_benchmark(
    orchestrator: Orchestrator,
    profile_id: str,
    user_id: str,
    questions_by_intent: dict[str, str],
) -> LatencyReport:
    """Measure latency for one question per intent."""
    report = LatencyReport()
    for intent, question in questions_by_intent.items():
        start = time.perf_counter()
        try:
            await orchestrator.answer(
                profile_id=profile_id,
                user_id=user_id,
                question=question,
            )
        except Exception:
            # A failure is still a measurement — the user would see it.
            pass
        latency_ms = (time.perf_counter() - start) * 1000.0
        report.results.append(
            LatencyResult(
                intent=intent,
                question=question,
                latency_ms=latency_ms,
            )
        )
    return report