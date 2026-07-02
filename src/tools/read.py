"""Read tool: read the full contents of a text file."""

from __future__ import annotations

from typing import Any

from src.tools.registry import ToolDefinition


def _read_tool(args: dict[str, Any]) -> str:
    """Read the contents of a file."""
    from pathlib import Path

    path = Path(args["path"]).expanduser()
    if not path.exists():
        return f"Error: file not found: {path}"
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"Error: {path} is not a text file"
    except Exception as e:
        return f"Error reading {path}: {e}"


READ_TOOL = ToolDefinition(
    name="read",
    description="Read the full contents of a text file.",
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file.",
            },
        },
        "required": ["path"],
    },
    function=_read_tool,
)
