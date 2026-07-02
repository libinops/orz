"""List tool: list files and directories inside a directory."""

from __future__ import annotations

from typing import Any

from speccode.service.tools.registry import ToolDefinition


def _list_tool(args: dict[str, Any]) -> str:
    """List files in a directory."""
    from pathlib import Path

    path = Path(args.get("path", ".")).expanduser()
    if not path.exists():
        return f"Error: directory not found: {path}"
    if not path.is_dir():
        return f"Error: {path} is not a directory"

    entries = []
    for entry in sorted(path.iterdir()):
        kind = "dir" if entry.is_dir() else "file"
        entries.append(f"{kind}: {entry.name}")
    return "\n".join(entries) or "(empty directory)"


LIST_TOOL = ToolDefinition(
    name="list",
    description="List files and directories inside a directory.",
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the directory. Defaults to the current directory.",
            },
        },
        "required": [],
    },
    function=_list_tool,
)
