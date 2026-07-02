"""Tool schema registry for the agent loop.

Each `ToolDefinition` carries the OpenAI function-tool schema plus a
callable that executes the tool from parsed JSON arguments.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

ToolFunction = Callable[[dict[str, Any]], str | Awaitable[str]]


class ToolDefinition:
    """One tool available to the agent."""

    def __init__(
        self,
        *,
        name: str,
        description: str,
        parameters: dict[str, Any],
        function: ToolFunction,
    ) -> None:
        self.name = name
        self.description = description
        self.parameters = parameters
        self.function = function

    def to_openai_schema(self) -> dict[str, Any]:
        """Return the OpenAI Chat Completions function-tool dict."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


BUILTIN_TOOLS: list[ToolDefinition] = []


# Imported lazily to avoid circular import (tool modules import ToolDefinition from this module).
from src.tools.read import READ_TOOL  # noqa: E402
from src.tools.list_tool import LIST_TOOL  # noqa: E402
from src.tools.bash import BASH_TOOL  # noqa: E402
from src.tools.edit import EDIT_TOOL  # noqa: E402
from src.tools.write import (WRITE_TOOL)  # noqa: E402
from src.tools.grep import GREP_TOOL  # noqa: E402

BUILTIN_TOOLS.extend([READ_TOOL, LIST_TOOL, BASH_TOOL, WRITE_TOOL, GREP_TOOL, EDIT_TOOL])
