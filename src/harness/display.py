import atexit
import os
import sys
from pathlib import Path

from harness.const import HISTORY_FILE, HISTORY_LENGTH
from harness.llm.client import LLMUsage
from harness.tools import ToolCall


def enable_input_history(path: Path = HISTORY_FILE) -> None:
    """Let the up/down arrows recall earlier inputs, kept across sessions in path."""
    try:
        import readline  # Importing it is what gives input() line editing and history.
    except ImportError:  # Not available on Windows.
        return

    readline.set_history_length(HISTORY_LENGTH)
    try:
        readline.read_history_file(path)
    except FileNotFoundError:
        pass

    def save() -> None:
        try:
            readline.write_history_file(path)
        except OSError as e:
            print(f"[Could not save input history to {path}: {e}]")

    atexit.register(save)


def input_without_history(prompt: str = "") -> str:
    """input(), but the line typed is not added to the up/down arrow history."""
    try:
        import readline
    except ImportError:  # Not available on Windows: no history to keep out of.
        return input(prompt)

    readline.set_auto_history(False)
    try:
        return input(prompt)
    finally:
        readline.set_auto_history(True)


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


def print_usage(steps: int, u: LLMUsage) -> None:
    """One dim line with the model calls and tokens used so far."""
    calls = "call" if steps == 1 else "calls"
    print(
        dim(
            f"[{steps} model {calls} · {u.input_tokens:,} in · "
            f"{u.output_tokens:,} out · {u.total_tokens:,} total]"
        )
    )


def yellow(text: str) -> str:
    return _ansi(text, "33")


def dim(text: str) -> str:
    return _ansi(text, "2")


def _ansi(text: str, code: str) -> str:
    # Plain text when piped or when NO_COLOR is set (https://no-color.org).
    if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
        return text
    return f"\033[{code}m{text}\033[0m"
