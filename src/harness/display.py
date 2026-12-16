import atexit
import os
import sys
import textwrap
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from harness.const import HISTORY_FILE, HISTORY_LENGTH
from harness.llm.client import LLMUsage
from harness.tools import ToolCall

INDENT = "  "
_depth = 0  # levels of indentation for log lines: one per phase they come from


@contextmanager
def indented() -> Generator[None]:
    """Indent log lines one level more while inside the block."""
    global _depth
    _depth += 1
    try:
        yield
    finally:
        _depth -= 1


def indent() -> str:
    """The prefix for log lines at the current level."""
    return INDENT * _depth


def log(text: str) -> None:
    """Print a log line, every line of it indented to the current level."""
    print(textwrap.indent(text, indent(), lambda _: True))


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
    log(yellow(f"[tool] {format_tool_call(call)}"))


def format_tool_call(call: ToolCall, max_arg_chars: int = 60) -> str:
    """One-line view of a tool call, e.g. read_file(path='a.txt'), with long arguments cut short."""
    args = []
    for name, value in call.input.items():
        shown = repr(value)
        if len(shown) > max_arg_chars:
            shown = shown[: max_arg_chars - 1] + "…"
        args.append(f"{name}={shown}")
    return f"{call.name}({', '.join(args)})"


def print_usage(steps: int, u: LLMUsage, context_tokens: int, compact_at: int) -> None:
    """One dim line with the model calls and tokens used so far, and the context's size
    against the size at which it is compacted."""
    calls = "call" if steps == 1 else "calls"
    print(
        dim(
            f"[{steps} model {calls} · {u.input_tokens:,} in "
            f"({u.cached_input_tokens:,} cached) · "
            f"{u.output_tokens:,} out · {u.total_tokens:,} total · "
            f"context {context_tokens:,}/{compact_at:,}]"
        )
    )


def print_phase_start() -> None:
    print(dim("[Phase started.]"))


def print_phase_end(steps: int, tokens: int) -> None:
    calls = "call" if steps == 1 else "calls"
    print(dim(f"[Phase ended: {steps} model {calls} · {tokens:,} tokens.]"))


def print_compacting(context_tokens: int) -> None:
    log(dim(f"[Context at {context_tokens:,} tokens; compacting the conversation…]"))


def print_compacted(summary_tokens: int) -> None:
    log(dim(f"[Compacted: a {summary_tokens:,}-token summary replaces the history.]"))


def yellow(text: str) -> str:
    return _ansi(text, "33")


def dim(text: str) -> str:
    return _ansi(text, "2")


def _ansi(text: str, code: str) -> str:
    # Plain text when piped or when NO_COLOR is set (https://no-color.org).
    if not sys.stdout.isatty() or os.getenv("NO_COLOR"):
        return text
    return f"\033[{code}m{text}\033[0m"
