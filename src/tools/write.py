"""Write tool: create, overwrite, or append content to a file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.tools.registry import ToolDefinition


def _write_tool(args: dict[str, Any]) -> str:
    """Write content to a file. Create, overwrite, or append based on mode."""
    path = Path(args["path"]).expanduser().resolve()
    content = args["content"]
    mode = args.get("mode", "overwrite")

    if mode not in ("create", "overwrite", "append", "prepend"):
        return f"Error: unknown mode '{mode}'. Use 'create', 'overwrite', 'append', or 'prepend'."

    # Create parent directories automatically
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if mode == "create":
            if path.exists():
                return f"Error: file already exists: {path}"
            path.write_text(content, encoding="utf-8")
            return f"Created file: {path} ({len(content)} bytes)"

        elif mode == "overwrite":
            path.write_text(content, encoding="utf-8")
            return f"Wrote file: {path} ({len(content)} bytes)"

        elif mode == "append":
            if path.exists():
                original_len = path.stat().st_size
                with path.open("a", encoding="utf-8") as f:
                    f.write(content)
                return f"Appended {len(content)} bytes to {path} (was {original_len} bytes)"
            else:
                path.write_text(content, encoding="utf-8")
                return f"Created file via append: {path} ({len(content)} bytes)"

        elif mode == "prepend":
            if path.exists():
                existing = path.read_text(encoding="utf-8")
                path.write_text(content + existing, encoding="utf-8")
                return f"Prepended {len(content)} bytes to {path}"
            else:
                path.write_text(content, encoding="utf-8")
                return f"Created file via prepend: {path} ({len(content)} bytes)"

    except PermissionError as e:
        return f"Error: permission denied: {e}"
    except OSError as e:
        return f"Error writing file: {e}"

    # Should not reach here
    return f"Error: unexpected state writing {path}"


WRITE_TOOL = ToolDefinition(
    name="write",
    description=(
        "Create a new file, overwrite an existing file, or append/prepend "
        "content to a file. Parent directories are created automatically. "
        "Use 'read' afterward to verify the result."
    ),
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file to write.",
            },
            "content": {
                "type": "string",
                "description": "The text content to write to the file.",
            },
            "mode": {
                "type": "string",
                "enum": ["create", "overwrite", "append", "prepend"],
                "description": (
                    "'create' — fail if file exists; "
                    "'overwrite' (default) — replace entire file; "
                    "'append' — add to end (creates if missing); "
                    "'prepend' — insert at beginning (creates if missing)."
                ),
            },
        },
        "required": ["path", "content"],
    },
    function=_write_tool,
)
