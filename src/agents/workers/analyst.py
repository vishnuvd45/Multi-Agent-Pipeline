"""Analysis worker agent — performs comparative analysis and trend identification."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from src.agents.base import BaseAgent
from src.tools.analysis import ANALYSIS_TOOLS

ANALYST_SYSTEM_PROMPT = """\
You are an Analysis Worker Agent. Your job is to perform comparative analysis, \
identify trends, and map stakeholders related to a given topic.

You have access to analysis tools for:
1. Comparing perspectives and viewpoints
2. Analyzing trends over time
3. Identifying key stakeholders and their positions

Your output should include:
- A structured analysis with clear categories
- Key trends and patterns identified
- Stakeholder mapping with positions and influence levels
- Actionable insights derived from the analysis

Be analytical and evidence-based. Present findings in a clear, structured format.\
"""


class AnalystWorker(BaseAgent):
    """Worker that performs analysis and comparison tasks."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="analyst_worker",
            llm=llm,
            system_prompt=ANALYST_SYSTEM_PROMPT,
            tools=ANALYSIS_TOOLS,
        )

    def analyze(self, task_description: str) -> str:
        """Execute an analysis task.

        Args:
            task_description: What to analyze.

        Returns:
            Analysis results and insights.
        """
        prompt = (
            f"Execute the following analysis task:\n\n"
            f"{task_description}\n\n"
            f"Use your analysis tools to compare perspectives, identify trends, "
            f"and map stakeholders. Provide a structured analysis."
        )
        return self.invoke(prompt)
