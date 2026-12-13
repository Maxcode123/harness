import os
import sys

from harness.tools import ToolCall


def print_tool_call(call: ToolCall) -> None:
    print(yellow(f"[tool] {format_tool_call(call)}"))


def format_tool_call(call: ToolCall, max_arg_chars: int = 60) -> str:
    """One-line view of a tool call, e.g. read_file(path='a.txt'), with long arguments cut short."""
    args = []
    for name, value in call.input.items():
        shown = repr(value)
        if len(shown) > max_arg_chars:
            shown = shown[: max_arg_chars - 1] + "…"
        args.append(f"{name}={shown}")
    return f"{call.name}({', '.join(args)})"


def yellow(text: str) -> str:
    # Plain text when piped or when NO_COLOR is set (https://no-color.org).
    if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
        return text
    return f"\033[33m{text}\033[0m"
