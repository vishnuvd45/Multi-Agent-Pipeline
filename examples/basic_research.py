"""Basic example: Run the pipeline on a research topic.

Usage:
    python examples/basic_research.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Settings
from src.graph import run_pipeline
from src.observability.logger import setup_logging


def main() -> None:
    setup_logging("INFO")

    settings = Settings(
        inject_failure=False,
        max_retries=2,
    )

    output = run_pipeline(
        topic="The impact of artificial intelligence on healthcare",
        settings=settings,
    )

    print("\n" + "=" * 60)
    print("PIPELINE RESULT")
    print("=" * 60)
    print(output.synthesized_result)
    print(f"\nTotal time: {output.total_execution_time_seconds:.2f}s")

    if output.judge_assessment:
        print(f"\nJudge Score: {output.judge_assessment.scores.overall}/10")
        print(f"Recommendation: {output.judge_assessment.recommendation}")


if __name__ == "__main__":
    main()
