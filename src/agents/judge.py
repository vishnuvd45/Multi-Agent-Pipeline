"""Judge agent that evaluates the quality of combined worker outputs."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from langchain_core.language_models import BaseChatModel

from src.agents.base import BaseAgent
from src.state import (
    JudgeAssessment,
    JudgeScore,
    PipelineState,
    TimelineEvent,
    WorkerResult,
)

logger = logging.getLogger(__name__)

JUDGE_SYSTEM_PROMPT = """\
You are a Judge Agent responsible for evaluating the quality of research outputs \
from multiple worker agents. You assess completeness, accuracy, coherence, and \
source quality.

You will receive:
1. The original research topic
2. The research plan
3. Results from each worker (some may have failed)
4. Any failure reports

Your job is to:
1. Score the output on five dimensions (1-10 each):
   - completeness: How thoroughly does the output cover the topic?
   - accuracy: How factually accurate is the information?
   - coherence: How well do the parts fit together?
   - source_quality: How reliable and diverse are the sources?
   - overall: Overall quality score
2. List strengths and weaknesses
3. Note any areas that are missing due to worker failures
4. Assess the impact of any failures on overall quality
5. Recommend: "accept" (good enough), "revise" (needs rework), or "reject" (unusable)

IMPORTANT: Respond with valid JSON in exactly this format:
{
  "scores": {
    "completeness": 8,
    "accuracy": 7,
    "coherence": 8,
    "source_quality": 7,
    "overall": 7
  },
  "strengths": ["strength 1", "strength 2"],
  "weaknesses": ["weakness 1"],
  "missing_areas": ["area 1"],
  "failure_impact": "Description of how failures affected quality",
  "recommendation": "accept",
  "detailed_feedback": "Detailed feedback text"
}\
"""


class JudgeAgent(BaseAgent):
    """Agent that evaluates the quality of worker outputs."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="judge",
            llm=llm,
            system_prompt=JUDGE_SYSTEM_PROMPT,
        )

    def evaluate(
        self,
        topic: str,
        plan_summary: str,
        worker_results: list[WorkerResult],
        failure_report: str,
    ) -> JudgeAssessment:
        """Evaluate the combined output of all workers.

        Args:
            topic: The original research topic.
            plan_summary: Summary of the plan.
            worker_results: Results from all workers.
            failure_report: Report of any failures.

        Returns:
            Structured quality assessment.
        """
        # Build evaluation prompt
        results_text = self._format_results(worker_results)

        prompt = (
            f"Evaluate the following research output:\n\n"
            f"TOPIC: {topic}\n\n"
            f"PLAN: {plan_summary}\n\n"
            f"WORKER RESULTS:\n{results_text}\n\n"
            f"FAILURE REPORT:\n{failure_report}\n\n"
            f"Provide your evaluation as JSON only, no other text."
        )

        response = self.invoke(prompt)

        try:
            json_str = response
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]

            data = json.loads(json_str.strip())
            assessment = JudgeAssessment(**data)
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to parse judge JSON, using fallback: %s", exc)
            assessment = self._fallback_assessment(worker_results, failure_report)

        return assessment

    @staticmethod
    def _format_results(results: list[WorkerResult]) -> str:
        """Format worker results for the judge prompt."""
        lines = []
        for r in results:
            lines.append(f"--- Worker: {r.worker_type} (Task: {r.task_id}) ---")
            lines.append(f"Status: {r.status}")
            if r.status == "failed":
                lines.append(f"Error: {r.error_message}")
                lines.append("Content: [No content — worker failed]")
            else:
                lines.append(f"Confidence: {r.confidence}")
                lines.append(f"Content:\n{r.content}")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _fallback_assessment(
        results: list[WorkerResult], failure_report: str
    ) -> JudgeAssessment:
        """Create a fallback assessment if LLM output cannot be parsed."""
        successful = [r for r in results if r.status == "success"]
        failed = [r for r in results if r.status == "failed"]
        total = len(results)

        completeness = max(1, int(10 * len(successful) / max(total, 1)))
        has_failures = len(failed) > 0

        return JudgeAssessment(
            scores=JudgeScore(
                completeness=completeness,
                accuracy=7 if not has_failures else 5,
                coherence=7 if not has_failures else 5,
                source_quality=6,
                overall=max(1, completeness - (2 if has_failures else 0)),
            ),
            strengths=[
                f"{len(successful)}/{total} workers completed successfully"
            ],
            weaknesses=(
                [f"{len(failed)} worker(s) failed"] if has_failures else []
            ),
            missing_areas=(
                [f"Data from {r.worker_type} worker" for r in failed]
                if has_failures
                else []
            ),
            failure_impact=(
                f"{len(failed)} worker(s) failed, reducing overall completeness "
                f"and potentially affecting accuracy of cross-referenced data."
                if has_failures
                else "No failures — all workers completed successfully."
            ),
            recommendation="accept" if completeness >= 6 else "revise",
            detailed_feedback="Assessment generated from worker completion metrics.",
        )


def judge_node(state: PipelineState) -> dict:
    """LangGraph node function for the Judge agent.

    Args:
        state: Current pipeline state.

    Returns:
        State update dict with judge assessment.
    """
    from src.config import get_settings
    from src.failure.handler import FailureHandler

    settings = get_settings()
    start_time = datetime.now(timezone.utc)

    failure_report = FailureHandler.build_failure_report(state.failures)
    plan_summary = state.plan.summary if state.plan else "No plan available"

    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=settings.model_name,
            temperature=settings.temperature,
            api_key=settings.openai_api_key,
        )
        judge = JudgeAgent(llm)
        assessment = judge.evaluate(
            topic=state.topic,
            plan_summary=plan_summary,
            worker_results=state.worker_results,
            failure_report=failure_report,
        )
    else:
        logger.info("No OpenAI API key — using deterministic judge fallback")
        assessment = JudgeAgent._fallback_assessment(state.worker_results, failure_report)

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    event = TimelineEvent(
        agent="judge",
        action=f"Evaluated output — recommendation: {assessment.recommendation}",
        start_time=start_time.isoformat(),
        end_time=end_time.isoformat(),
        duration_seconds=round(duration, 3),
        status="completed",
        details=f"Overall score: {assessment.scores.overall}/10",
    )

    # Determine if rework is needed
    rework_requested = (
        assessment.recommendation == "revise"
        and state.rework_count < 1  # allow at most 1 rework cycle
    )

    rework_tasks = []
    if rework_requested and state.plan:
        # Re-run failed tasks
        failed_types = {
            r.worker_type for r in state.worker_results if r.status == "failed"
        }
        rework_tasks = [
            t.id for t in state.plan.sub_tasks if t.worker_type in failed_types
        ]

    return {
        "judge_assessment": assessment,
        "rework_requested": rework_requested,
        "rework_tasks": rework_tasks,
        "rework_count": state.rework_count + (1 if rework_requested else 0),
        "current_phase": "judging_complete",
        "timeline": [event],
    }
