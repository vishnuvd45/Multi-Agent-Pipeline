"""Planner agent that decomposes research topics into sub-tasks."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from langchain_core.language_models import BaseChatModel

from src.agents.base import BaseAgent
from src.state import Plan, PipelineState, SubTask, TimelineEvent

logger = logging.getLogger(__name__)

PLANNER_SYSTEM_PROMPT = """\
You are a Research Planning Agent. Your job is to take a research topic and \
decompose it into 3-5 concrete, parallel sub-tasks that can be executed by \
specialized worker agents.

You have three types of workers available:
1. **research** — Searches for and synthesizes information from various sources.
2. **analyst** — Performs comparative analysis, trend identification, and stakeholder mapping.
3. **fact_checker** — Validates claims, checks source consistency, and detects bias.

For each sub-task, provide:
- A unique ID (task_1, task_2, etc.)
- A short title
- A detailed description of what the worker should do
- Which worker_type should handle it (research, analyst, or fact_checker)
- Priority (1 = highest, 5 = lowest)
- Complexity (low, medium, or high)

IMPORTANT: You MUST respond with valid JSON in exactly this format:
{
  "topic": "the original topic",
  "summary": "brief plan summary",
  "sub_tasks": [
    {
      "id": "task_1",
      "title": "Task title",
      "description": "Detailed description",
      "worker_type": "research",
      "priority": 1,
      "complexity": "medium"
    }
  ]
}

Create a balanced plan that uses all three worker types. Aim for 3-4 sub-tasks \
that together will produce a comprehensive research output.\
"""


class PlannerAgent(BaseAgent):
    """Agent that creates a structured research plan from a topic."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="planner",
            llm=llm,
            system_prompt=PLANNER_SYSTEM_PROMPT,
        )

    def create_plan(self, topic: str) -> Plan:
        """Create a research plan for the given topic.

        Args:
            topic: The research topic or question.

        Returns:
            A structured Plan with sub-tasks.
        """
        prompt = (
            f"Create a research plan for the following topic:\n\n"
            f"Topic: {topic}\n\n"
            f"Respond with the JSON plan only, no other text."
        )

        response = self.invoke(prompt)

        # Parse JSON from the response
        try:
            # Try to extract JSON from the response (handle markdown code blocks)
            json_str = response
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]

            data = json.loads(json_str.strip())
            plan = Plan(**data)
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to parse planner JSON, using fallback: %s", exc)
            plan = self._fallback_plan(topic)

        logger.info(
            "Plan created: %d sub-tasks for topic '%s'",
            len(plan.sub_tasks),
            topic,
        )
        return plan

    @staticmethod
    def _fallback_plan(topic: str) -> Plan:
        """Create a default plan if LLM output cannot be parsed."""
        return Plan(
            topic=topic,
            summary=f"Research plan for: {topic}",
            sub_tasks=[
                SubTask(
                    id="task_1",
                    title=f"Research {topic}",
                    description=f"Search for and synthesize key information about {topic}, covering recent developments, major findings, and expert opinions.",
                    worker_type="research",
                    priority=1,
                    complexity="medium",
                ),
                SubTask(
                    id="task_2",
                    title=f"Analyze trends in {topic}",
                    description=f"Analyze trends, compare perspectives, and identify key stakeholders related to {topic}.",
                    worker_type="analyst",
                    priority=2,
                    complexity="medium",
                ),
                SubTask(
                    id="task_3",
                    title=f"Fact-check claims about {topic}",
                    description=f"Verify key claims found in research about {topic}, check source consistency, and assess potential biases.",
                    worker_type="fact_checker",
                    priority=2,
                    complexity="medium",
                ),
            ],
        )


def planner_node(state: PipelineState) -> dict:
    """LangGraph node function for the Planner agent.

    Args:
        state: Current pipeline state.

    Returns:
        State update dict with the plan and timeline event.
    """
    from src.config import get_settings

    settings = get_settings()
    start_time = datetime.now(timezone.utc)

    # Try LLM-powered planning if API key is available, otherwise use deterministic fallback
    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=settings.model_name,
            temperature=settings.temperature,
            api_key=settings.openai_api_key,
        )
        planner = PlannerAgent(llm)
        plan = planner.create_plan(state.topic)
    else:
        logger.info("No OpenAI API key found — using deterministic planner fallback")
        plan = PlannerAgent._fallback_plan(state.topic)

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    event = TimelineEvent(
        agent="planner",
        action=f"Created plan with {len(plan.sub_tasks)} sub-tasks",
        start_time=start_time.isoformat(),
        end_time=end_time.isoformat(),
        duration_seconds=round(duration, 3),
        status="completed",
        details=f"Sub-tasks: {', '.join(t.title for t in plan.sub_tasks)}",
    )

    return {
        "plan": plan,
        "current_phase": "planning_complete",
        "timeline": [event],
    }
