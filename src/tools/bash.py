"""Bash tool: run a shell command and return its output."""

from __future__ import annotations

from typing import Any

from src.tools.registry import ToolDefinition


def _bash_tool(args: dict[str, Any]) -> str:
    """Run a shell command and return its output."""
    import subprocess

    command = args["command"]
    timeout = args.get("timeout", 30)
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=float(timeout),
            check=False,
        )
        output = result.stdout
        if result.stderr:
            output += f"\nstderr:\n{result.stderr}"
        if result.returncode != 0:
            output += f"\nexit code: {result.returncode}"
        return output
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as e:
        return f"Error running command: {e}"


BASH_TOOL = ToolDefinition(
    name="bash",
    description="Run a shell command and return stdout/stderr.",
    parameters={
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "Shell command to execute.",
            },
            "timeout": {
                "type": "number",
                "description": "Timeout in seconds. Default 30.",
            },
        },
        "required": ["command"],
    },
    function=_bash_tool,
)
