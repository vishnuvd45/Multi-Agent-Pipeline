"""Research worker agent — searches and synthesizes information."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from src.agents.base import BaseAgent
from src.tools.search import SEARCH_TOOLS

RESEARCH_SYSTEM_PROMPT = """\
You are a Research Worker Agent. Your job is to search for information on a \
given topic and synthesize it into a clear, well-sourced summary.

You have access to web search and source verification tools. Use them to:
1. Search for relevant information on the assigned topic
2. Verify the reliability of your sources
3. Synthesize findings into a comprehensive summary

Your output should be a well-structured summary that includes:
- Key findings with specific details and data points
- Source attributions for each major claim
- An assessment of information quality and gaps

Be thorough but concise. Focus on factual, verifiable information.\
"""


class ResearchWorker(BaseAgent):
    """Worker that searches for and synthesizes information."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="research_worker",
            llm=llm,
            system_prompt=RESEARCH_SYSTEM_PROMPT,
            tools=SEARCH_TOOLS,
        )

    def research(self, task_description: str) -> str:
        """Execute a research task.

        Args:
            task_description: What to research.

        Returns:
            Synthesized research findings.
        """
        prompt = (
            f"Execute the following research task:\n\n"
            f"{task_description}\n\n"
            f"Use your search tools to find information, then synthesize "
            f"a comprehensive summary with source citations."
        )
        return self.invoke(prompt)
