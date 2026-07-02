"""Edit tool: replace all occurrences of a string in a file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.tools.registry import ToolDefinition


def _edit_tool(args: dict[str, Any]) -> str:
    """Replace all occurrences of a string in a file with a new string."""
    path = Path(args["path"]).expanduser()
    if not path.exists() or not path.is_file():
        return f"Error: file not found: {path}"

    old = args.get("old", "")
    new = args.get("new", "")

    if not old:
        return "Error: 'old' string must not be empty"

    original = path.read_text(encoding="utf-8")
    updated = original.replace(old, new)

    if updated == original:
        return f"No changes made to {path}: string not found"

    path.write_text(updated, encoding="utf-8")
    count = original.count(old)
    return f"Applied replacement to {path} ({count} occurrence(s))"


EDIT_TOOL = ToolDefinition(
    name="edit",
    description=(
        "Replace all occurrences of a string in a file with a new string. "
        "Read the file first with 'read' to see its current content."
    ),
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file to edit.",
            },
            "old": {
                "type": "string",
                "description": "The exact string to find and replace.",
            },
            "new": {
                "type": "string",
                "description": "The replacement string.",
            },
        },
        "required": ["path", "old", "new"],
    },
    function=_edit_tool,
)
