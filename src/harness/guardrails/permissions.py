from harness.display import input_without_history, yellow
from harness.guardrails.const import ASK_FIRST
from harness.tools import ToolCall


def ask_permission(call: ToolCall) -> bool:
    """Ask the user whether call may run, showing its full input. Anything but yes is a no."""
    print(yellow(f"[permission] {call.name} wants to run with:"))
    for name, value in call.input.items():
        print(f"  {name}: {value}")
    try:
        # No colour here: the line editor would show the escape codes as text.
        answer = input_without_history("Allow? [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in {"y", "yes"}


def needs_permission(call: ToolCall) -> bool:
    return call.name in ASK_FIRST
