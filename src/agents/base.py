"""Base agent class providing shared functionality."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)


class BaseAgent:
    """Base class for all pipeline agents.

    Provides a unified interface for LLM interaction with tool support.
    """

    def __init__(
        self,
        name: str,
        llm: BaseChatModel,
        system_prompt: str,
        tools: list[BaseTool] | None = None,
    ):
        self.name = name
        self.llm = llm
        self.system_prompt = system_prompt
        self.tools = tools or []

        # Bind tools to the LLM if any are provided
        if self.tools:
            self.llm_with_tools = llm.bind_tools(self.tools)
        else:
            self.llm_with_tools = llm

    def invoke(self, prompt: str) -> str:
        """Invoke the agent with a user prompt and return the text response.

        Handles tool calls in a simple loop: invoke, check for tool calls,
        execute tools, feed results back, repeat until a final text response.

        Args:
            prompt: The user/system prompt for this agent invocation.

        Returns:
            The agent's final text response.
        """
        messages: list[Any] = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]

        max_tool_rounds = 5
        for _round in range(max_tool_rounds):
            response = self.llm_with_tools.invoke(messages)
            messages.append(response)

            # If no tool calls, we have the final answer
            if not response.tool_calls:
                return response.content or ""

            # Execute each tool call
            from langchain_core.messages import ToolMessage

            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]

                # Find matching tool
                tool_fn = next(
                    (t for t in self.tools if t.name == tool_name), None
                )
                if tool_fn is None:
                    result = f"Error: Tool '{tool_name}' not found."
                else:
                    try:
                        result = tool_fn.invoke(tool_args)
                    except Exception as exc:
                        result = f"Tool error: {exc}"

                messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"],
                    )
                )

        # Fallback: if we ran out of rounds, get a final answer without tools
        messages.append(
            HumanMessage(
                content="Please provide your final answer based on the information gathered."
            )
        )
        response = self.llm.invoke(messages)
        return response.content or ""
