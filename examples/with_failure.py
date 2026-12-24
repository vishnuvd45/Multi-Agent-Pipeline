"""Example: Run the pipeline with deliberate failure injection.

This demonstrates the full failure-handling pipeline:
1. Planner creates the plan
2. Workers start in parallel
3. One worker fails (fact_checker by default)
4. Retry logic kicks in with exponential backoff
5. After retries exhaust: graceful degradation
6. Judge notes missing data and adjusts scores
7. Final output explains what happened

Usage:
    python examples/with_failure.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Settings
from src.graph import run_pipeline
from src.observability.logger import setup_logging


def main() -> None:
    setup_logging("DEBUG")

    print("=" * 60)
    print("FAILURE HANDLING DEMO")
    print("=" * 60)
    print()
    print("This run will inject a failure into the fact_checker worker.")
    print("Watch the logs to see:")
    print("  1. Planner creating the research plan")
    print("  2. Workers dispatched in parallel")
    print("  3. Fact-checker worker FAILING")
    print("  4. Retry attempts with exponential backoff")
    print("  5. Graceful degradation after retries exhaust")
    print("  6. Judge adjusting scores for missing data")
    print("  7. Final output with failure report")
    print()
    print("-" * 60)

    settings = Settings(
        inject_failure=True,
        failure_target_worker="fact_checker",
        max_retries=2,
        retry_base_delay=0.5,  # Shorter delay for demo
    )

    output = run_pipeline(
        topic="The future of renewable energy technology",
        settings=settings,
    )

    # Display results
    print("\n" + "=" * 60)
    print("PIPELINE RESULT")
    print("=" * 60)
    print(output.synthesized_result)

    print("\n" + "=" * 60)
    print("FAILURE REPORT")
    print("=" * 60)
    print(output.failure_report)

    print("\n" + "=" * 60)
    print("WORKER STATUS SUMMARY")
    print("=" * 60)
    for r in output.worker_results:
        status_marker = {
            "success": "[OK]",
            "partial": "[PARTIAL]",
            "failed": "[FAILED]",
        }.get(r.status, "[?]")
        print(f"  {status_marker} {r.worker_type} (task: {r.task_id}) — retries: {r.retry_count}")
        if r.error_message:
            print(f"    Error: {r.error_message}")

    if output.judge_assessment:
        print(f"\nJudge Score: {output.judge_assessment.scores.overall}/10")
        print(f"Recommendation: {output.judge_assessment.recommendation}")
        if output.judge_assessment.failure_impact:
            print(f"Failure Impact: {output.judge_assessment.failure_impact}")

    print(f"\nTotal time: {output.total_execution_time_seconds:.2f}s")


if __name__ == "__main__":
    main()
