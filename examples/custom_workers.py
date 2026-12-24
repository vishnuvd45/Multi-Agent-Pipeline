"""Example: How to create and integrate custom worker agents.

This example shows how to extend the pipeline with a custom worker type.
In a real project you would:
1. Create a new worker class extending BaseAgent
2. Register it in the worker routing logic
3. Add custom tools for it

Usage:
    python examples/custom_workers.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool

from src.agents.base import BaseAgent


# Step 1: Define custom tools
@tool
def summarize_text(text: str, max_sentences: int = 3) -> str:
    """Summarize a text passage into key sentences.

    Args:
        text: Text to summarize.
        max_sentences: Maximum number of sentences.

    Returns:
        Summarized text.
    """
    sentences = text.split(". ")
    summary = ". ".join(sentences[:max_sentences])
    return f"Summary ({min(max_sentences, len(sentences))} sentences): {summary}."


# Step 2: Create the custom worker
class SummarizerWorker(BaseAgent):
    """Custom worker that specializes in summarization."""

    def __init__(self, llm: BaseChatModel):
        super().__init__(
            name="summarizer_worker",
            llm=llm,
            system_prompt=(
                "You are a Summarizer Worker Agent. Your job is to create "
                "concise, accurate summaries of research findings. Focus on "
                "key takeaways and actionable insights."
            ),
            tools=[summarize_text],
        )

    def summarize(self, task_description: str) -> str:
        """Execute a summarization task."""
        return self.invoke(
            f"Summarize the following:\n\n{task_description}\n\n"
            f"Provide a concise summary with key takeaways."
        )


# Step 3: To integrate with the pipeline, add to src/graph.py:
#
#   elif worker_input.worker_type == "summarizer":
#       from examples.custom_workers import SummarizerWorker
#       worker = SummarizerWorker(llm)
#       return worker.summarize(worker_input.task_description)
#
# Then include sub-tasks with worker_type="summarizer" in the plan.


def main() -> None:
    """Demonstrate the custom worker standalone."""
    print("Custom Worker Example")
    print("=" * 40)
    print()
    print("The SummarizerWorker class extends BaseAgent with custom tools.")
    print("To integrate it with the pipeline:")
    print()
    print("1. Add the worker class (as shown above)")
    print("2. Register it in src/graph.py's _run_worker_core function")
    print("3. Include sub-tasks with worker_type='summarizer' in plans")
    print()
    print("See the source code for implementation details.")


if __name__ == "__main__":
    main()
