"""CLI: run the full Phase 7 evaluation.

Usage:
    python scripts/run_full_evaluation.py

Requires:
- RAG_ENABLED=true
- AI_ENABLED=true
- Ollama running
- MongoDB running
- Chroma store populated
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.llm.provider_factory import get_llm_provider
from app.ai_engine.orchestration.orchestrator import Orchestrator
from app.core.database import (
    close_mongo_connection,
    connect_to_mongo,
    get_database,
)
from app.core.config import get_settings
from tests.ai_engine.context._fixtures import make_sample_d1
from tests.ai_engine.evaluation.extended_dataset import EXTENDED_DATASET
from tests.ai_engine.evaluation.hallucination_checker import (
    HallucinationChecker,
)
from tests.ai_engine.evaluation.quality_report import check_quality


async def main() -> None:
    # Connect to Mongo so the orchestrator can use the snapshot service.
    await connect_to_mongo(get_settings())
    try:
        settings = get_ai_settings()
        llm = get_llm_provider(settings)
        context = ContextBuilder().build(
            profile_timezone="Asia/Kolkata",
            d1=make_sample_d1(),
        )
        checker = HallucinationChecker(context)

        hallucination_findings = 0
        quality_passed = 0
        quality_failed = 0
        citation_count = 0
        total = 0

        print(f"Running evaluation over {len(EXTENDED_DATASET)} questions...")
        print("(This takes ~2-4 minutes for all questions)\n")

        for item in EXTENDED_DATASET:
            total += 1
            from app.ai_engine.prompts.interpretation_prompt import build_messages

            messages = build_messages(
                context=context,
                question=item.question,
                language="en",
                intent=item.intent,
            )
            try:
                response = await llm.generate(messages=messages)
            except Exception as exc:
                print(f"  [ERROR] {item.question[:50]}: {exc}")
                continue

            report = checker.check(response.text)
            hallucination_findings += report.definite_count

            quality = check_quality(
                question=item.question,
                answer=response.text,
                language="en",
                had_retrieval=False,  # not measuring RAG here
            )
            if quality.all_passed:
                quality_passed += 1
            else:
                quality_failed += 1

            if any(
                p in response.text.lower()
                for p in ("according to", "brihaspati", "bphs", "parashara")
            ):
                citation_count += 1

            status = "OK" if report.is_clean else f"HALLUC({report.definite_count})"
            qstatus = "QOK" if quality.all_passed else "QFAIL"
            print(f"  [{status}] [{qstatus}] {item.question[:55]}")

        print(f"\n{'='*60}")
        print(f"Evaluation complete over {total} questions")
        print(f"  Definite hallucinations: {hallucination_findings}")
        print(f"  Quality passed:          {quality_passed}/{total}")
        print(f"  Quality failed:          {quality_failed}")
        print(f"  Citations present:       {citation_count}/{total}")
        print(f"{'='*60}")

        if hallucination_findings > 0:
            print(
                f"\n⚠ {hallucination_findings} hallucinations detected. "
                "Review the [HALLUC] lines above."
            )
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())