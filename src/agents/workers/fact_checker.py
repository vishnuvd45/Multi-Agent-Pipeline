"""Fact-checking worker agent — validates claims and checks consistency."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from src.agents.base import BaseAgent
from src.tools.validation import VALIDATION_TOOLS

FACT_CHECKER_SYSTEM_PROMPT = """\
You are a Fact-Checking Worker Agent. Your job is to validate claims, check \
source consistency, and detect potential biases in information about a given topic.

You have access to validation tools for:
1. Verifying individual factual claims
2. Checking consistency across multiple sources
3. Detecting bias in text passages

Your output should include:
- Verification results for key claims (verified, likely true, partially true, etc.)
- Source consistency assessment
- Bias analysis
- An overall reliability score and recommendation

Be rigorous and objective. Flag any claims that cannot be independently verified.\
"""


class FactCheckerWorker(BaseAgent):
    """Worker that validates claims and checks information quality."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="fact_checker_worker",
            llm=llm,
            system_prompt=FACT_CHECKER_SYSTEM_PROMPT,
            tools=VALIDATION_TOOLS,
        )

    def fact_check(self, task_description: str) -> str:
        """Execute a fact-checking task.

        Args:
            task_description: What to verify and validate.

        Returns:
            Fact-checking results and reliability assessment.
        """
        prompt = (
            f"Execute the following fact-checking task:\n\n"
            f"{task_description}\n\n"
            f"Use your verification tools to validate claims, check source "
            f"consistency, and analyze for bias. Provide a detailed report."
        )
        return self.invoke(prompt)
