"""Grep tool: search for patterns in files using grep/ripgrep."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from speccode.service.tools.registry import ToolDefinition


_GREP_HEAD_LIMIT = 200


def _rg_available() -> bool:
    """Return True if ripgrep (rg) is available on PATH."""
    try:
        result = subprocess.run(
            ["rg", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, PermissionError):
        return False


def _grep_tool(args: dict[str, Any]) -> str:
    """Search files for a pattern using grep (or ripgrep if available)."""
    pattern = args.get("pattern", "")
    if not pattern:
        return "Error: 'pattern' is required"

    path = Path(args.get("path", ".")).expanduser().resolve()
    if not path.exists():
        return f"Error: path not found: {path}"

    glob_filter = args.get("glob_filter")
    output_mode = args.get("output_mode", "content")
    case_insensitive = args.get("case_insensitive", False)
    show_line_numbers = args.get("show_line_numbers", True)
    head_limit = args.get("head_limit", _GREP_HEAD_LIMIT)
    context_before = args.get("context_before")
    context_after = args.get("context_after")
    context_both = args.get("context_both")

    # Detect ripgrep availability by trying to run it
    use_rg = _rg_available()

    if use_rg:
        cmd = _build_rg_command(
            pattern=pattern,
            path=path,
            glob_filter=glob_filter,
            output_mode=output_mode,
            case_insensitive=case_insensitive,
            show_line_numbers=show_line_numbers,
            head_limit=head_limit,
            context_before=context_before,
            context_after=context_after,
            context_both=context_both,
        )
    else:
        cmd = _build_grep_command(
            pattern=pattern,
            path=path,
            glob_filter=glob_filter,
            output_mode=output_mode,
            case_insensitive=case_insensitive,
            show_line_numbers=show_line_numbers,
            head_limit=head_limit,
            context_before=context_before,
            context_after=context_after,
            context_both=context_both,
        )

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return "Error: grep timed out after 30s"
    except Exception as e:
        return f"Error running grep: {e}"

    if result.returncode == 0:
        output = result.stdout
        if not output.strip():
            return "No matches found."
        # Truncate very long output for the model
        lines = output.split("\n")
        if len(lines) > head_limit:
            output = "\n".join(lines[:head_limit])
            output += f"\n... (truncated, {len(lines)} total lines)"
        return output
    elif result.returncode == 1:
        # grep returns 1 when no matches found
        return "No matches found."
    else:
        stderr = result.stderr.strip()
        if stderr:
            return f"grep error: {stderr}"
        return f"grep exited with code {result.returncode}"


def _build_rg_command(
    *,
    pattern: str,
    path: Path,
    glob_filter: str | None,
    output_mode: str,
    case_insensitive: bool,
    show_line_numbers: bool,
    head_limit: int | None,
    context_before: int | None,
    context_after: int | None,
    context_both: int | None,
) -> list[str]:
    cmd = ["rg", "--no-heading"]

    if case_insensitive:
        cmd.append("-i")

    if output_mode == "files_with_matches":
        cmd.append("-l")
    elif output_mode == "count":
        cmd.append("-c")
    else:
        # content mode: show matching lines
        if not show_line_numbers:
            cmd.append("-N")

    if context_both is not None:
        cmd.extend(["-C", str(context_both)])
    elif context_before is not None:
        cmd.extend(["-B", str(context_before)])
    elif context_after is not None:
        cmd.extend(["-A", str(context_after)])

    if glob_filter:
        cmd.extend(["-g", glob_filter])

    if head_limit is not None and output_mode in ("content", "files_with_matches"):
        # rg's --max-count limits matches per file; we use head_limit as total cap
        # by piping through head
        pass  # handled via shell pipeline below

    cmd.extend([pattern, str(path)])

    if head_limit is not None:
        # Wrap in shell pipeline to cap total output lines
        shell_cmd = " ".join(cmd) + f" | head -n {head_limit}"
        return ["bash", "-c", shell_cmd]

    return cmd


def _build_grep_command(
    *,
    pattern: str,
    path: Path,
    glob_filter: str | None,
    output_mode: str,
    case_insensitive: bool,
    show_line_numbers: bool,
    head_limit: int | None,
    context_before: int | None,
    context_after: int | None,
    context_both: int | None,
) -> list[str]:
    cmd = ["grep", "-r", "--binary-files=without-match"]

    if case_insensitive:
        cmd.append("-i")

    if output_mode == "files_with_matches":
        cmd.append("-l")
    elif output_mode == "count":
        cmd.append("-c")
    else:
        if show_line_numbers:
            cmd.append("-n")

    if context_both is not None:
        cmd.extend(["-C", str(context_both)])
    elif context_before is not None:
        cmd.extend(["-B", str(context_before)])
    elif context_after is not None:
        cmd.extend(["-A", str(context_after)])

    if glob_filter:
        cmd.extend(["--include", glob_filter])

    cmd.append(pattern)
    if path.is_dir():
        cmd.append(str(path))
    else:
        cmd.append(str(path))

    return cmd


GREP_TOOL = ToolDefinition(
    name="grep",
    description=(
        "Search files for a text pattern. By default returns matching lines "
        "with line numbers. Supports case-insensitive search, file-type "
        "filtering, and context lines. Uses ripgrep when available for "
        "better performance."
    ),
    parameters={
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "The search pattern (regex or literal string).",
            },
            "path": {
                "type": "string",
                "description": "Directory or file to search. Defaults to current directory.",
            },
            "glob_filter": {
                "type": "string",
                "description": "File glob filter, e.g. '*.py' or '*.{py,go}'.",
            },
            "output_mode": {
                "type": "string",
                "enum": ["content", "files_with_matches", "count"],
                "description": (
                    "'content' (default) — show matching lines; "
                    "'files_with_matches' — list filenames only; "
                    "'count' — show match counts per file."
                ),
            },
            "case_insensitive": {
                "type": "boolean",
                "description": "Perform case-insensitive search.",
            },
            "show_line_numbers": {
                "type": "boolean",
                "description": "Show line numbers in content mode. Default true.",
            },
            "head_limit": {
                "type": "integer",
                "description": f"Maximum number of lines to return. Default {_GREP_HEAD_LIMIT}.",
            },
            "context_before": {
                "type": "integer",
                "description": "Number of context lines to show before each match.",
            },
            "context_after": {
                "type": "integer",
                "description": "Number of context lines to show after each match.",
            },
            "context_both": {
                "type": "integer",
                "description": "Number of context lines to show before and after each match.",
            },
        },
        "required": ["pattern"],
    },
    function=_grep_tool,
)
