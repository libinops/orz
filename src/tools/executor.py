"""Execute tool calls produced by the agent loop.

`ToolExecutor` mirrors panda's `ToolExecutor`: it looks up a tool by
name, parses the JSON arguments, runs the tool function, and returns a
result string suitable for appending back to the chat session.
"""

from __future__ import annotations

import asyncio
import json

from src.tools.registry import ToolDefinition


class ToolExecutor:
    """Run tool calls against a registry of `ToolDefinition`s."""

    def __init__(self, tools: list[ToolDefinition]) -> None:
        self._tools: dict[str, ToolDefinition] = {t.name: t for t in tools}

    async def execute(self, *, tool_call_id: str, name: str, arguments: str) -> str:
        """Execute a single tool call and return its result string.

        Errors are returned as strings so the model can see what went wrong
        and retry; they are never raised.
        """
        tool = self._tools.get(name)
        if tool is None:
            return f"Error: tool '{name}' not found"

        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError as e:
            return f"Error: invalid JSON arguments: {e}"

        try:
            result = tool.function(args)
            if asyncio.iscoroutine(result):
                result = await result
            return str(result)
        except Exception as e:
            return f"Error executing tool '{name}': {e}"
